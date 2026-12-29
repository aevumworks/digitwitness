"""Review exact named flat int64 struct rows against an approved source plan."""
import argparse
from decimal import Decimal,InvalidOperation
import hashlib
import json
from pathlib import Path
import re
from arrow_struct_identity import rows_from_columns,assess

LIMIT=2*1024*1024
def sha(raw):return hashlib.sha256(raw).hexdigest()
def read(path):
    with Path(path).open("rb") as f:raw=f.read(LIMIT+1)
    if len(raw)>LIMIT:raise ValueError("input size budget")
    return raw
def unique(items):
    out={}
    for k,v in items:
        if k in out:raise ValueError("duplicate JSON key")
        out[k]=v
    return out
def nonfinite(_):raise ValueError("nonfinite JSON")
def decimal(token):
    d=Decimal(token)
    if not d.is_finite() or abs(d.as_tuple().exponent)>10000 or len(d.as_tuple().digits)>1000:
        raise ValueError("decimal token budget")
    return d
def load(raw):
    return json.loads(raw.decode("utf-8"),object_pairs_hook=unique,parse_constant=nonfinite,parse_float=decimal)
def fields(obj,keys):
    if type(obj) is not dict or set(obj)!=set(keys):raise ValueError("unexpected fields")
def identifier(x):
    if type(x) is not str or not re.fullmatch("[A-Za-z0-9_.-]{1,100}",x):raise ValueError("invalid row identity")
    return x
def review(plan_raw,pin,candidate_raw):
    if not re.fullmatch("[0-9a-f]{64}",pin) or sha(plan_raw)!=pin:raise ValueError("unapproved plan")
    plan,candidate=load(plan_raw),load(candidate_raw)
    fields(plan,("schema","row_ids","names","columns","validity"))
    fields(candidate,("schema","plan_sha256","rows"))
    if plan["schema"]!="arrow-struct-plan-v1" or candidate["schema"]!="arrow-struct-rows-v1" or candidate["plan_sha256"]!=pin:
        raise ValueError("stale or unsupported input")
    expected=rows_from_columns(plan["names"],plan["columns"],plan["validity"])
    ids=plan["row_ids"];rows=candidate["rows"]
    if type(ids) is not list or len(ids)!=len(expected) or len(set(identifier(x) for x in ids))!=len(ids) or type(rows) is not list or len(rows)!=len(ids):
        raise ValueError("row roster mismatch")
    actual=[]
    for id,r in zip(ids,rows):
        fields(r,("id","value"))
        if identifier(r["id"])!=id:raise ValueError("row identity/order mismatch")
        value=r["value"]
        if value is not None:
            if type(value) is not dict or len(value)>256 or any(type(v) not in (int,Decimal,bool,type(None)) for v in value.values()):
                raise ValueError("flat numeric/null observation required")
            if any(len(k.encode("utf-8"))>4096 for k in value):raise ValueError("observed name budget")
        actual.append(value)
    out=assess(expected,actual)
    return {"plan_sha256":pin,"candidate_sha256":sha(candidate_raw),"matches":out["matches"],
            "rows":out["rows"],"differences":[{"id":ids[x["row"]],"kind":x["kind"]} for x in out["differences"]]}
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("plan");p.add_argument("candidate");p.add_argument("--require-plan-sha256",required=True);a=p.parse_args()
    try:r=review(read(a.plan),a.require_plan_sha256,read(a.candidate))
    except (OSError,ValueError,TypeError,UnicodeError,InvalidOperation,RecursionError,OverflowError):
        print(json.dumps({"status":"unavailable"}));return 2
    print(json.dumps(r,sort_keys=True));return int(not r["matches"])
if __name__=="__main__":raise SystemExit(main())
