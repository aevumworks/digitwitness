"""Verify exact ordered rolling membership against an approved date roster."""
import argparse
import hashlib
import json
from pathlib import Path
import re
from business_window_receipt import window_bounds

LIMIT=2*1024*1024

def sha(raw):return hashlib.sha256(raw).hexdigest()
def read(p):
    with Path(p).open("rb") as f:raw=f.read(LIMIT+1)
    if len(raw)>LIMIT:raise ValueError("byte budget")
    return raw
def unique(pairs):
    out={}
    for k,v in pairs:
        if k in out:raise ValueError("duplicate key")
        out[k]=v
    return out
def nonfinite(_):raise ValueError("nonfinite")
def load(raw):
    return json.loads(raw.decode("utf-8"),object_pairs_hook=unique,parse_constant=nonfinite)
def require(obj,keys):
    if type(obj) is not dict or set(obj)!=set(keys):raise ValueError("unexpected fields")
def row_id(value):
    if type(value) is not str or not re.fullmatch("[A-Za-z0-9_.-]{1,100}",value):raise ValueError("invalid ID")
    return value

def review(plan_raw,approved_sha,candidate_raw):
    if not re.fullmatch("[0-9a-f]{64}",approved_sha) or sha(plan_raw)!=approved_sha:
        raise ValueError("unapproved plan")
    plan,observed=load(plan_raw),load(candidate_raw)
    require(plan,("schema","rows","days","closed"))
    require(observed,("schema","plan_sha256","windows"))
    if plan["schema"]!="business-window-plan-v1" or observed["schema"]!="business-window-observed-v1" or observed["plan_sha256"]!=approved_sha:
        raise ValueError("invalid or stale roster")
    if type(plan["rows"]) is not list or not 1<=len(plan["rows"])<=10000 or type(observed["windows"]) is not dict:
        raise ValueError("bounded roster required")
    ids=[];dates=[]
    for row in plan["rows"]:
        require(row,("id","date"))
        ids.append(row_id(row["id"]));dates.append(row["date"])
    if len(set(ids))!=len(ids) or set(ids)!=set(observed["windows"]):
        raise ValueError("missing or duplicate target identity")
    valid=set(ids)
    bounds=window_bounds(dates,plan["days"],plan["closed"])
    mismatches=[]
    for id,(start,stop) in zip(ids,bounds):
        members=observed["windows"][id]
        if type(members) is not list or len(members)>len(ids) or any(type(m) is not str or m not in valid for m in members) or len(set(members))!=len(members):
            raise ValueError("invalid member roster")
        if len(members)!=stop-start or any(m!=ids[start+i] for i,m in enumerate(members)):
            mismatches.append(id)
    return {"matches":not mismatches,"plan_sha256":approved_sha,
            "candidate_sha256":sha(candidate_raw),"windows":len(ids),"mismatching_ids":mismatches}
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("plan");p.add_argument("candidate");p.add_argument("--require-plan-sha256",required=True);a=p.parse_args()
    try:r=review(read(a.plan),a.require_plan_sha256,read(a.candidate))
    except (OSError,ValueError,TypeError,UnicodeError,RecursionError,OverflowError):
        print(json.dumps({"status":"unavailable"}));return 2
    print(json.dumps(r,sort_keys=True));return int(not r["matches"])
if __name__=="__main__":raise SystemExit(main())
