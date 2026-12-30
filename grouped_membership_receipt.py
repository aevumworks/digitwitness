"""Check exact row membership in an independently observed grouped delivery."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
import re

from grouped_integer_receipt import MAX_ROWS,NULL,INTEGER,integer,read
from grouped_integer_table import parser,key_tuple,policy

def _members(raw,identity,keys,amount,exact=False):
    columns=[identity,*keys,amount]
    rows=parser(raw);header=next(rows,None)
    if (not header or len(header)>64 or len(set(header))!=len(header)
        or any(not 1<=len(x)<=128 or "\x00" in x for x in header)
        or not set(columns)<=set(header) or (exact and header!=columns)):
        raise ValueError("explicit unique columns required")
    indexes=[header.index(k) for k in columns]
    for n,row in enumerate(rows,1):
        if n>MAX_ROWS or len(row)!=len(header):raise ValueError("row budget/schema")
        i,*values=[row[j] for j in indexes]
        if not i or i==NULL or len(i)>256 or "\x00" in i:
            raise ValueError("invalid/duplicate row identity")
        key=key_tuple(values[:-1]);v=values[-1]
        yield i, (key,None if v==NULL else integer(v,INTEGER))

def membership(raw,identity,keys,amount,exact=False):
    result={}
    for i, value in _members(raw,identity,keys,amount,exact):
        if i in result:raise ValueError("invalid/duplicate row identity")
        result[i]=value
    return result

def review(source,observed,pin,identity,keys,amount,expected_policy=None):
    digest=hashlib.sha256(source).hexdigest()
    if not re.fullmatch("[0-9a-f]{64}",pin) or digest!=pin:raise ValueError("source pin")
    group_policy=policy(keys,amount)
    if not 1<=len(identity)<=128 or "\x00" in identity or identity in [*keys,amount]:
        raise ValueError("distinct identity required")
    policy_pin=hashlib.sha256(json.dumps({"group_policy":group_policy,"identity":identity},sort_keys=True,separators=(",",":")).encode()).hexdigest()
    if expected_policy is not None and expected_policy!=policy_pin:raise ValueError("policy pin")
    # Keep source values only until their observed row is compared. The
    # observed identity set is still needed to reject repeats, including
    # unexpected IDs. Sort discrepancies by approved source order.
    a={}
    for ordinal,(i,value) in enumerate(_members(source,identity,keys,amount)):
        if i in a:raise ValueError("invalid/duplicate row identity")
        a[i]=(ordinal,value)
    source_rows=len(a)
    seen=set();different=[];extra=0
    for i,(other,w) in _members(observed,identity,keys,amount,True):
        if i in seen:raise ValueError("invalid/duplicate row identity")
        seen.add(i)
        entry=a.pop(i,None)
        if entry is None:
            extra+=1;continue
        ordinal,(key,v)=entry
        fields=[k for k,x,y in zip(keys,key,other) if x!=y]
        if v!=w:fields.append(amount)
        if fields:different.append({"source_row_ordinal":ordinal,"fields":fields})
    missing=[ordinal for ordinal,_ in a.values()]
    different.sort(key=lambda row:row["source_row_ordinal"])
    return {"matched":not(missing or different or extra),"source_sha256":digest,"policy_sha256":policy_pin,
            "observed_sha256":hashlib.sha256(observed).hexdigest(),"source_rows":source_rows,"observed_rows":len(seen),
            "missing_row_ordinals":missing,"different_rows":different,"unexpected_rows":extra}

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("source",type=Path);p.add_argument("observed",type=Path)
    p.add_argument("--identity",required=True);p.add_argument("--group-key",action="append",required=True);p.add_argument("--amount",required=True)
    p.add_argument("--require-source-sha256",required=True);p.add_argument("--require-policy-sha256")
    a=p.parse_args()
    try:r=review(read(a.source),read(a.observed),a.require_source_sha256,a.identity,a.group_key,a.amount,a.require_policy_sha256)
    except (ValueError,OSError,TypeError,csv.Error,RecursionError):p.exit(2,"group membership evidence unavailable\n")
    print(json.dumps(r,sort_keys=True));return int(not r["matched"])
if __name__=="__main__":raise SystemExit(main())
