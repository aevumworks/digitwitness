"""Read-only exact trailing (t-window,t] integer sum and count receipt."""
import argparse
import csv
from collections import deque
import hashlib
import json
from pathlib import Path
import re

from grouped_integer_receipt import MAX_ROWS,INTEGER,TOTAL,COUNT,rows,integer,read

def _expected_rows(raw,window):
    if type(window)!=int or not 1<=window<10**40:raise ValueError("positive bounded nanosecond window")
    seen=set();active=deque();total=0;count=0;previous=None
    for key,time,value in rows(raw,["id","timestamp_ns","value"]):
        if not key or key in seen:raise ValueError("unique row identity required")
        seen.add(key)
        t=integer(time,INTEGER);v=integer(value,INTEGER)
        if previous is not None and t<previous:raise ValueError("nondecreasing timestamp order required")
        previous=t
        while active and active[0][0]<=t-window:
            bucket=active.popleft();total-=bucket[1]
            count-=bucket[2] if len(bucket)==3 else 1
        # Identical timestamps leave the trailing window together. Retain
        # their exact sum and count, while still yielding each prefix row
        # in its original order. Unique timestamps keep the small tuple.
        if active and active[-1][0]==t:
            bucket=active[-1]
            active[-1]=(t,bucket[1]+v,(bucket[2] if len(bucket)==3 else 1)+1)
        else:active.append((t,v))
        total+=v;count+=1
        yield key,(count,total)
    if not seen:raise ValueError("nonempty source roster")


def expected(raw,window):
    return dict(_expected_rows(raw,window))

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
    b=observed(received)
    received_count=len(b)
    missing=[];changed=[];source_count=0
    for i,(key,want) in enumerate(_expected_rows(source,window)):
        source_count+=1
        got=b.pop(key,None)
        if got is None:missing.append(i)
        else:
            fields=[f for f,x,y in zip(("window_count","window_sum"),want,got) if x!=y]
            if fields:changed.append({"source_row_ordinal":i,"fields":fields})
    extra=len(b)
    return {"matched":not(missing or changed or extra),"source_sha256":digest,
            "received_sha256":hashlib.sha256(received).hexdigest(),"window_ns":str(window),
            "source_rows":source_count,"received_rows":received_count,"missing_row_ordinals":missing,
            "different_rows":changed,"unexpected_rows":extra,
            "scope":"right-closed trailing integer windows in approved row order; no raw identifiers, values or recomputation of candidate"}

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("source",type=Path);p.add_argument("received",type=Path)
    p.add_argument("--require-source-sha256",required=True);p.add_argument("--window-ns",required=True);a=p.parse_args()
    try:r=review(read(a.source),read(a.received),a.require_source_sha256,integer(a.window_ns,INTEGER))
    except (ValueError,OSError,TypeError,csv.Error,RecursionError):p.exit(2,"rolling integer evidence unavailable\n")
    print(json.dumps(r,sort_keys=True));return int(not r["matched"])
if __name__=="__main__":raise SystemExit(main())
