"""Read-only pinned sparse-slice stored-identity review for signed int64 values."""
import argparse
import hashlib
import json
from pathlib import Path
import re
from sparse_slice_receipt import project

LIMIT=2*1024*1024
def read(path):
    with Path(path).open("rb") as f:raw=f.read(LIMIT+1)
    if len(raw)>LIMIT:raise ValueError("input byte budget")
    return raw
def sha(raw):return hashlib.sha256(raw).hexdigest()
def unique(items):
    out={}
    for k,v in items:
        if k in out:raise ValueError("duplicate key")
        out[k]=v
    return out
def nonfinite(_):raise ValueError("nonfinite")
def decode(raw):return json.loads(raw.decode("utf-8"),object_pairs_hook=unique,parse_constant=nonfinite)
def fields(obj,keys):
    if type(obj) is not dict or set(obj)!=set(keys):raise ValueError("unexpected fields")
def signed(x):
    if type(x) is not int or not -2**63<=x<2**63:raise ValueError("signed int64 required")
    return x
def roster(rows):
    if type(rows) is not list or not 1<=len(rows)<=128:raise ValueError("invalid case roster")
    out={}
    for row in rows:
        if type(row) is not dict:raise ValueError("invalid case")
        name=row.get("id")
        if type(name) is not str or not re.fullmatch(r"[A-Za-z0-9_.-]{1,80}",name) or name in out:raise ValueError("duplicate or invalid case id")
        out[name]=row
    return out
def record(data):
    fields(data,("length","positions","values","fill","kind","dtype"))
    p,v=data["positions"],data["values"]
    if type(p) is not list or type(v) is not list or len(p)!=len(v) or len(p)>10000:raise ValueError("invalid stored roster")
    project(data["length"],p,slice(None,None,1))
    for x in v:signed(x)
    signed(data["fill"])
    if data["kind"] not in ("integer","block") or data["dtype"]!="int64":raise ValueError("unsupported storage profile")
    return data
def review(plan_raw,pin,candidate_raw):
    if not re.fullmatch(r"[0-9a-f]{64}",pin) or sha(plan_raw)!=pin:raise ValueError("unapproved plan")
    p,c=decode(plan_raw),decode(candidate_raw)
    fields(p,("schema","cases"));fields(c,("schema","plan_sha256","cases"))
    if p["schema"]!="sparse-slice-plan-v1" or c["schema"]!="sparse-slice-capture-v1" or c["plan_sha256"]!=pin:raise ValueError("invalid/stale plan")
    cases,observations=roster(p["cases"]),roster(c["cases"])
    if set(cases)!=set(observations):raise ValueError("case roster mismatch")
    rows=[]
    for name,case in sorted(cases.items()):
        fields(case,("id","source","slice"));field=case["slice"]
        if type(field) is not list or len(field)!=3:raise ValueError("slice must have three fields")
        for x in field:
            if x is not None:signed(x)
        source=record(case["source"])
        n,pairs=project(source["length"],source["positions"],slice(*field))
        want={**source,"length":n,"positions":[i for i,j in pairs],"values":[source["values"][j] for i,j in pairs]}
        observation=observations[name]
        fields(observation,("id","result"));actual=record(observation["result"])
        checks={key:want[key]==actual[key] for key in want}
        rows.append({"id":name,"checks":checks,"matches":all(checks.values())})
    return {"cases":len(rows),"matches":sum(r["matches"] for r in rows),"rows":rows,"plan_sha256":pin,"candidate_sha256":sha(candidate_raw)}
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("plan");p.add_argument("candidate");p.add_argument("--require-plan-sha256",required=True);a=p.parse_args()
    try:r=review(read(a.plan),a.require_plan_sha256,read(a.candidate))
    except (OSError,ValueError,TypeError,UnicodeError,RecursionError):
        print(json.dumps({"status":"unavailable"}));return 2
    print(json.dumps(r,sort_keys=True));return int(r["cases"]!=r["matches"])
if __name__=="__main__":raise SystemExit(main())
