"""Exact sample covariance by approved group and trailing row window."""
import argparse
import csv
from collections import deque
from fractions import Fraction
import hashlib
import json
from pathlib import Path
import re

from grouped_integer_receipt import INTEGER,MAX_ROWS,NULL,integer,read,rows

WIDE=re.compile(r"(?:0|-?[1-9][0-9]{0,95})\Z")
def expected(raw,window):
    if type(window)!=int or not 2<=window<=MAX_ROWS:raise ValueError("bounded sample window")
    pairs={};seen=set();state={}
    for key,group,tx,ty in rows(raw,["id","group","x","y"]):
        if not key or key in seen or not group or len(group)>256 or group==NULL or "\x00" in group:
            raise ValueError("unique ID and literal group required")
        seen.add(key);x=integer(tx,INTEGER);y=integer(ty,INTEGER)
        q=state.get(group)
        if q is None:q=state[group]=[deque(),0,0,0]
        queue=q[0]
        queue.append((x,y));q[1]+=x;q[2]+=y;q[3]+=x*y
        if len(queue)>window:
            a,b=queue.popleft();q[1]-=a;q[2]-=b;q[3]-=a*b
        pairs[(group,key)]=Fraction(window*q[3]-q[1]*q[2],window*(window-1)) if len(queue)==window else None
    if not pairs:raise ValueError("nonempty approved source")
    return pairs

def _observed_rows(raw):
    for key,group,n,d in rows(raw,["id","group","cov_num","cov_den"]):
        pair=(group,key)
        if not key or not group or len(group)>256 or group==NULL or "\x00" in group:
            raise ValueError("unique observed group,row")
        if n==d==NULL:value=None
        else:
            num=integer(n,WIDE);den=integer(d,WIDE)
            if den<=0:raise ValueError("positive denominator")
            value=Fraction(num,den)
        yield pair,value

def observed(raw):
    result={}
    for pair,value in _observed_rows(raw):
        if pair in result:raise ValueError("unique observed group,row")
        result[pair]=value
    return result

def review(source,received,pin,window,allow_null_cross_group=False):
    digest=hashlib.sha256(source).hexdigest()
    if not re.fullmatch("[0-9a-f]{64}",pin) or digest!=pin:raise ValueError("source pin")
    a=expected(source,window)
    seen=set();different_pairs=set()
    ids=groups=None
    null_cross=misbound=unexpected=0
    for pair,value in _observed_rows(received):
        if pair in seen:raise ValueError("unique observed group,row")
        seen.add(pair)
        if pair in a:
            if a[pair]!=value:different_pairs.add(pair)
            continue
        # Cross-group rosters are only needed when an extra row occurs.
        if ids is None:
            ids={i for _,i in a};groups={g for g,_ in a}
        known=pair[0] in groups and pair[1] in ids
        if known and value is None:
            null_cross+=1
            if allow_null_cross_group:continue
        elif known:misbound+=1
        unexpected+=1
    missing=[];different=[]
    for i,pair in enumerate(a):
        if pair not in seen:missing.append(i)
        elif pair in different_pairs:different.append(i)
    return {"matched":not(missing or different or unexpected),"source_sha256":digest,
            "observed_sha256":hashlib.sha256(received).hexdigest(),"window":window,
            "source_rows":len(a),"observed_rows":len(seen),"missing_row_ordinals":missing,
            "different_row_ordinals":different,"unexpected_rows":unexpected,
            "cross_group_null_placeholders":null_cross,"cross_group_nonnull_rows":misbound,
            "allow_null_cross_group":allow_null_cross_group,
            "scope":"exact rational sample covariance, ddof=1, full last-N group rows, unique source identity; no float tolerance"}

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("source",type=Path);p.add_argument("observed",type=Path)
    p.add_argument("--require-source-sha256",required=True);p.add_argument("--window",type=int,required=True)
    p.add_argument("--allow-null-cross-group",action="store_true");a=p.parse_args()
    try:r=review(read(a.source),read(a.observed),a.require_source_sha256,a.window,a.allow_null_cross_group)
    except (ValueError,OSError,TypeError,csv.Error,RecursionError):p.exit(2,"group covariance evidence unavailable\n")
    print(json.dumps(r,sort_keys=True));return int(not r["matched"])
if __name__=="__main__":raise SystemExit(main())
