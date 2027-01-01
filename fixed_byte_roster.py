"""Review exact fixed-width byte records with a separately approved width and row roster."""
import argparse
import hashlib
import json
from pathlib import Path
import re


def physical(value,width):
    if type(width) is not int or not 1<=width<=4096 or not isinstance(value,bytes) or len(value)>width:
        raise ValueError("declared fixed byte width and bytes value required")
    return value.ljust(width,b"\0")


def review(plan,observed):
    width=plan["width"];records=plan["records"]
    if type(width) is not int or not 1<=width<=4096 or not isinstance(records,dict) or not records or len(records)>100000 or not isinstance(observed,dict):
        raise ValueError("bounded fixed-width roster")
    if any(type(k) is not str or not k or not isinstance(v,str) or not re.fullmatch(f"[0-9a-f]{{{2*width}}}",v) for k,v in records.items()):
        raise ValueError("exact physical source row bytes required")
    missing=sorted(records.keys()-observed.keys())
    unexpected=sorted(observed.keys()-records.keys())
    wrong=sorted(k for k in records.keys()&observed.keys() if records[k]!=observed[k])
    return {"matched":not (missing or unexpected or wrong),"missing":missing,"unexpected":unexpected,"wrong":wrong}


def unique(pairs):
    out={}
    for k,v in pairs:
        if k in out:raise ValueError("duplicate row identity")
        out[k]=v
    return out


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("plan",type=Path)
    p.add_argument("observed",type=Path)
    p.add_argument("--plan-sha256",required=True)
    a=p.parse_args()
    try:
        raw=a.plan.read_bytes()
        if hashlib.sha256(raw).hexdigest()!=a.plan_sha256:raise ValueError("approved digest")
        out=review(json.loads(raw,object_pairs_hook=unique),json.loads(a.observed.read_bytes(),object_pairs_hook=unique))
    except (OSError,ValueError,TypeError,KeyError):
        p.exit(2,"invalid fixed-width evidence\n")
    print(json.dumps(out,sort_keys=True))
    return int(not out["matched"])


if __name__=="__main__":
    raise SystemExit(main())
