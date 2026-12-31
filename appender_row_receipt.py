"""Check appended integer payloads by independent row identity, not totals."""
import argparse
from collections import Counter
import hashlib,json
from pathlib import Path

def rows(data):
    if not isinstance(data,list) or len(data)>100000:raise ValueError("bounded row roster")
    if any(not isinstance(row,list) or len(row)!=2 or any(type(x) is not int or not -(2**63)<=x<2**63 for x in row) for row in data):
        raise ValueError("signed 64-bit ID and value pairs required")
    return data

def review(plan,observed):
    approved=rows(plan);actual=rows(observed)
    wanted=dict(approved)
    if len(wanted)!=len(approved):raise ValueError("unique approved ID")
    seen=Counter(x[0] for x in actual);received=dict(actual)
    missing=sorted(wanted.keys()-received.keys());extra=sorted(received.keys()-wanted.keys())
    duplicates=sorted(k for k,v in seen.items() if v>1)
    changed=sorted(k for k in wanted.keys()&received.keys() if seen[k]==1 and wanted[k]!=received[k])
    return {"match":not(missing or extra or duplicates or changed),
            "missing":missing,"extra":extra,"duplicate_ids":duplicates,"changed_ids":changed,
            "count_equal":len(approved)==len(actual),"sum_equal":sum(x[1] for x in approved)==sum(x[1] for x in actual)}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("plan",type=Path);p.add_argument("actual",type=Path)
    p.add_argument("--require-plan-sha256",required=True);a=p.parse_args()
    try:
        def read(path):
            with path.open("rb") as f:raw=f.read(8*1024*1024+1)
            if len(raw)>8*1024*1024:raise ValueError("byte budget")
            return raw
        raw=read(a.plan)
        if hashlib.sha256(raw).hexdigest()!=a.require_plan_sha256:raise ValueError("approval pin")
        r=review(json.loads(raw),json.loads(read(a.actual)))
    except (ValueError,OSError,TypeError):p.exit(2,"appended row evidence unavailable\n")
    print(json.dumps(r,sort_keys=True));return int(not r["match"])

if __name__=="__main__":raise SystemExit(main())
