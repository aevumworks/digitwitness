"""Verify a named physical temporal-delivery roster without NumPy or Arrow."""
import argparse
import json
import re
from arrow_snapshot_review import read,sha,load,fields
from arrow_temporal_validity import MIN
TYPES={f"{t}[{u}]" for t in ("timestamp","duration") for u in ("s","ms","us","ns")}

def word(x):
    if type(x) is not str or not re.fullmatch(r"-?(?:0|[1-9][0-9]{0,18})",x) or x=="-0":
        raise ValueError("canonical signed decimal required")
    n=int(x)
    if not MIN<=n<2**63:raise ValueError("outside int64")
    return n
def valid_record(r):
    fields(r,("type","words","valid"))
    if type(r["type"]) is not str or r["type"] not in TYPES:raise ValueError("unsupported temporal type")
    w,v=r["words"],r["valid"]
    if type(w) is not list or type(v) is not list or not 1<=len(w)<=10000 or len(w)!=len(v) or any(type(x) is not bool for x in v):
        raise ValueError("invalid value/validity roster")
    return [word(x) for x in w],v
def roster(rows):
    if type(rows) is not list or not 1<=len(rows)<=128:raise ValueError("invalid case roster")
    out={}
    for r in rows:
        if type(r) is not dict:raise ValueError("invalid case")
        k=r.get("id")
        if type(k) is not str or not re.fullmatch(r"[A-Za-z0-9_.-]{1,100}",k) or k in out:raise ValueError("invalid/duplicate ID")
        out[k]=r
    return out
def review(plan_raw,pin,candidate_raw):
    if not re.fullmatch(r"[0-9a-f]{64}",pin) or sha(plan_raw)!=pin:raise ValueError("unapproved plan")
    p,c=load(plan_raw),load(candidate_raw)
    fields(p,("schema","cases"));fields(c,("schema","plan_sha256","cases"))
    if p["schema"]!="arrow-temporal-plan-v1" or c["schema"]!="arrow-temporal-capture-v1" or c["plan_sha256"]!=pin:raise ValueError("invalid/stale capture")
    a,b=roster(p["cases"]),roster(c["cases"])
    if set(a)!=set(b):raise ValueError("case roster differs")
    rows=[]
    for k,p in sorted(a.items()):
        fields(p,("id","layout","source"));c=b[k];fields(c,("id","result"))
        if p["layout"] not in ("whole","slice","chunked"):raise ValueError("invalid layout")
        source,observed=p["source"],c["result"]
        sw,sv=valid_record(source);ow,ov=valid_record(observed)
        same_length=len(sw)==len(ow)
        checks={"type":source["type"]==observed["type"],"length":same_length,
                "validity":same_length and sv==ov,
                "valid_payload":same_length and all(not v or (ov[i] and sw[i]==ow[i]) for i,v in enumerate(sv))}
        rows.append({"id":k,"checks":checks,"matches":all(checks.values())})
    return {"cases":len(rows),"matches":sum(x["matches"] for x in rows),"rows":rows,"plan_sha256":pin,"candidate_sha256":sha(candidate_raw)}
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("plan");p.add_argument("candidate");p.add_argument("--require-plan-sha256",required=True);a=p.parse_args()
    try:r=review(read(a.plan),a.require_plan_sha256,read(a.candidate))
    except (OSError,ValueError,TypeError,UnicodeError,RecursionError):
        print(json.dumps({"status":"unavailable"}));return 2
    print(json.dumps(r,sort_keys=True));return int(r["cases"]!=r["matches"])
if __name__=="__main__":raise SystemExit(main())
