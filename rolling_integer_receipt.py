"""Read-only exact trailing (t-window,t] integer sum and count receipt."""
import argparse
import csv
from collections import deque
import hashlib
import json
from pathlib import Path
import re

from grouped_integer_receipt import MAX_ROWS,INTEGER,TOTAL,COUNT,rows,integer,read

def expected(raw,window):
    if type(window)!=int or not 1<=window<10**40:raise ValueError("positive bounded nanosecond window")
    result={};active=deque();total=0;previous=None
    for key,time,value in rows(raw,["id","timestamp_ns","value"]):
        if not key or key in result:raise ValueError("unique row identity required")
        t=integer(time,INTEGER);v=integer(value,INTEGER)
        if previous is not None and t<previous:raise ValueError("nondecreasing timestamp order required")
        previous=t
        while active and active[0][0]<=t-window:
            _,old=active.popleft();total-=old
        active.append((t,v));total+=v
        result[key]=(len(active),total)
    if not result:raise ValueError("nonempty source roster")
    return result

def observed(raw):
    result={}
    for key,count,total in rows(raw,["id","window_count","window_sum"]):
        if not key or key in result:raise ValueError("unique observed row identity")
        n=integer(count,COUNT)
        if not 1<=n<=MAX_ROWS:raise ValueError("window count")
        result[key]=(n,integer(total,TOTAL))
    return result

def review(source,received,pin,window):
    digest=hashlib.sha256(source).hexdigest()
    if not re.fullmatch("[0-9a-f]{64}",pin) or digest!=pin:raise ValueError("approved source pin")
    a=expected(source,window);b=observed(received)
    missing=[];changed=[]
    for i,(key,want) in enumerate(a.items()):
        if key not in b:missing.append(i)
        else:
            fields=[f for f,x,y in zip(("window_count","window_sum"),want,b[key]) if x!=y]
            if fields:changed.append({"source_row_ordinal":i,"fields":fields})
    extra=len(b.keys()-a.keys())
    return {"matched":not(missing or changed or extra),"source_sha256":digest,
            "received_sha256":hashlib.sha256(received).hexdigest(),"window_ns":str(window),
            "source_rows":len(a),"received_rows":len(b),"missing_row_ordinals":missing,
            "different_rows":changed,"unexpected_rows":extra,
            "scope":"right-closed trailing integer windows in approved row order; no raw identifiers, values or recomputation of candidate"}

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("source",type=Path);p.add_argument("received",type=Path)
    p.add_argument("--require-source-sha256",required=True);p.add_argument("--window-ns",required=True);a=p.parse_args()
    try:r=review(read(a.source),read(a.received),a.require_source_sha256,integer(a.window_ns,INTEGER))
    except (ValueError,OSError,TypeError,csv.Error,RecursionError):p.exit(2,"rolling integer evidence unavailable\n")
    print(json.dumps(r,sort_keys=True));return int(not r["matched"])
if __name__=="__main__":raise SystemExit(main())
