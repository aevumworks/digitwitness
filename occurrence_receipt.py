"""Compare independently approved expanded timed calendar occurrence rosters."""
import argparse
from datetime import datetime,timezone
import hashlib
import json
from pathlib import Path
import re

LIMIT=2*1024*1024
TS=re.compile(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d{1,6})?(?:Z|[+-]\d{2}:\d{2})\Z")

def instant(v):
    if type(v) is not str or not TS.fullmatch(v):raise ValueError("explicit timezone-aware timestamp required")
    if v.endswith("-00:00"):raise ValueError("unknown UTC offset is not a known instant")
    d=datetime.fromisoformat(v.replace("Z","+00:00"))
    if d.utcoffset() is None:raise ValueError("missing UTC offset")
    return d.astimezone(timezone.utc).isoformat().replace("+00:00","Z")

def decode(raw):
    if type(raw) is not bytes or len(raw)>LIMIT:raise ValueError("bounded roster bytes required")
    def unique(pairs):
        d={}
        for k,v in pairs:
            if k in d:raise ValueError("duplicate JSON key")
            d[k]=v
        return d
    a=json.loads(raw,object_pairs_hook=unique)
    if type(a) is not list or len(a)>10000:raise ValueError("bounded explicit expanded roster required")
    return a

def roster(rows):
    out={}
    for row in rows:
        if type(row) is not dict or set(row)!={"uid","recurrence_id","start","end"}:
            raise ValueError("exact timed occurrence fields required")
        uid=row["uid"]
        if type(uid) is not str or not uid or len(uid)>512:raise ValueError("occurrence UID unavailable")
        rid=instant(row["recurrence_id"])
        start,end=instant(row["start"]),instant(row["end"])
        if datetime.fromisoformat(end.replace("Z","+00:00"))<datetime.fromisoformat(start.replace("Z","+00:00")):
            raise ValueError("negative occurrence duration")
        k=(uid,rid)
        if k in out:raise ValueError("duplicate occurrence identity")
        out[k]=(start,end)
    return out

def review(approved,candidate,pin):
    if hashlib.sha256(approved).hexdigest()!=pin:raise ValueError("approved roster pin mismatch")
    a,b=roster(decode(approved)),roster(decode(candidate))
    missing=sorted(a.keys()-b.keys());extra=sorted(b.keys()-a.keys())
    changed=sorted(k for k in a.keys()&b.keys() if a[k]!=b[k])
    return {"expected_count":len(a),"actual_count":len(b),"matches":not(missing or extra or changed),
            "missing":[list(k) for k in missing],"extra":[list(k) for k in extra],"time_changed":[list(k) for k in changed]}

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("approved",type=Path);p.add_argument("actual",type=Path);p.add_argument("--require-approved-sha256",required=True);a=p.parse_args()
    try:
        def read(path):
            with path.open("rb") as f:return f.read(LIMIT+1)
        r=review(read(a.approved),read(a.actual),a.require_approved_sha256)
    except (ValueError,OSError,TypeError,RecursionError,OverflowError):
        print(json.dumps({"status":"unavailable"}));return 2
    print(json.dumps(r,sort_keys=True));return int(not r["matches"])
if __name__=="__main__":raise SystemExit(main())
