"""Verify declared offset datetime, local clock or named-zone identity.
Bounded ISO strings; this is not a general timezone or scheduling engine.
"""
import argparse
from datetime import datetime,timezone
import hashlib
import json
import re
from pathlib import Path
from zoneinfo import ZoneInfo,ZoneInfoNotFoundError

PAT=re.compile(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}(?::\d{2}(?:\.\d{1,6})?)?(Z|[+-]\d{2}:\d{2})(?:\[([A-Za-z0-9_+./-]{1,128})\])?\Z",re.ASCII)
def parse(s):
    if type(s) is not str or len(s)>192:raise ValueError("invalid timestamp")
    m=PAT.fullmatch(s)
    if not m or m.group(1)=="-00:00":raise ValueError("missing/unknown offset")
    offset=m.group(1)
    if offset!="Z":
        hh,mm=map(int,offset[1:].split(":"))
        if hh>18 or mm>59 or (hh==18 and mm):raise ValueError("invalid offset")
    zone=m.group(2)
    value=datetime.fromisoformat(s.split("[",1)[0])
    if zone:
        if any(q in ("",".","..") for q in zone.split("/")):raise ValueError("zone name")
        actual=value.astimezone(ZoneInfo(zone))
        if actual.replace(tzinfo=None)!=value.replace(tzinfo=None) or actual.utcoffset()!=value.utcoffset():
            raise ValueError("zone/offset inconsistent")
    return value,zone
def review(contract,capture):
    if type(contract) is not dict or set(contract)!={"schema","source","policy"} or contract.get("schema")!="digitwitness.time-projection.v1" or contract.get("policy") not in ("instant","wall_offset","zone_identity"):
        raise ValueError("contract")
    if type(capture) is not dict or set(capture)!={"value"}:raise ValueError("capture")
    v,z=parse(contract["source"]);a,az=parse(capture["value"])
    if contract["policy"]=="zone_identity" and z is None:raise ValueError("source has no named zone")
    same_instant=v.astimezone(timezone.utc)==a.astimezone(timezone.utc)
    same_wall=v.replace(tzinfo=None)==a.replace(tzinfo=None)
    same_offset=v.utcoffset()==a.utcoffset()
    same_zone=z==az
    target=contract["policy"]
    return {"match":same_instant if target=="instant" else same_wall and same_offset if target=="wall_offset" else same_wall and same_offset and same_zone,
            "instant_equal":same_instant,"wall_equal":same_wall,"offset_equal":same_offset,"zone_label_equal":same_zone}
def unique(pairs):
    out={}
    for k,v in pairs:
        if k in out:raise ValueError("duplicate key")
        out[k]=v
    return out
def load(path):
    with Path(path).open("rb") as f:b=f.read(65537)
    if len(b)>65536:raise ValueError("file budget")
    return b,json.loads(b,object_pairs_hook=unique)
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("contract");p.add_argument("observed");p.add_argument("--require-contract-sha256",required=True);a=p.parse_args()
    try:
        b,c=load(a.contract)
        if hashlib.sha256(b).hexdigest()!=a.require_contract_sha256:raise ValueError("pin")
        _,o=load(a.observed);r=review(c,o)
    except (ValueError,OSError,UnicodeError,ZoneInfoNotFoundError,OverflowError,RecursionError):p.exit(2,"time projection evidence unavailable\n")
    print(json.dumps(r,sort_keys=True));return int(not r["match"])
if __name__=="__main__":raise SystemExit(main())
