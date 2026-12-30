"""Exact multi-column grouped integer summary export and read-only review.

Local CPython 3.12 input aggregation, 100,000 rows, complete results
equal to 5acbaea. Distinct 100k keys: extra traced peak 46,357,743
to 32,949,085 bytes; three-run median 0.608 to 0.449 s. Repeated
integer literals with 3,000 composite keys: 0.954 to 0.282 s, unchanged
peak. Distinct literals with the same 3,000-key roster took 0.353
to 0.402 s (bounded cache overhead), unchanged peak. Inputs already
allocated; not total process RSS or an end-to-end export claim.
"""
import argparse
import csv
from functools import lru_cache
import hashlib
import io
import json
from pathlib import Path
import re

from grouped_integer_receipt import MAX_BYTES,MAX_ROWS,NULL,INTEGER,TOTAL,COUNT,integer,read

FIELDS=("row_count","value_count","amount_sum")

def policy(keys,amount):
    if (not 1<=len(keys)<=8 or len(set(keys))!=len(keys) or amount in keys or set(keys)&set(FIELDS)
        or any(not isinstance(x,str) or not 1<=len(x)<=128 or "\x00" in x for x in [*keys,amount])):
        raise ValueError("distinct bounded key and value column names required")
    return hashlib.sha256(json.dumps({"keys":keys,"amount":amount,"null":NULL},sort_keys=True,separators=(",",":")).encode()).hexdigest()

def parser(raw):
    if len(raw)>MAX_BYTES:raise ValueError("CSV byte budget")
    return csv.reader(io.StringIO(raw.decode("utf8"),newline=""),strict=True)

def key_tuple(items):
    if any(len(x)>256 or "\x00" in x for x in items):raise ValueError("group key budget")
    return tuple(items)

def source_table(raw,keys,amount):
    csvrows=parser(raw);header=next(csvrows,None)
    if (not header or len(header)>64 or len(set(header))!=len(header)
        or any(not 1<=len(x)<=128 or "\x00" in x for x in header)
        or not set([*keys,amount])<=set(header)):
        raise ValueError("explicit unique source columns required")
    indexes=[header.index(k) for k in keys];a=header.index(amount)
    result={};n=0
    parse_amount=lru_cache(maxsize=256)(lambda value:integer(value,INTEGER))
    for row in csvrows:
        n+=1
        if n>MAX_ROWS or len(row)!=len(header):raise ValueError("source row budget/schema")
        key=key_tuple([row[i] for i in indexes])
        count=result.setdefault(key,[0,0,0])
        count[0]+=1
        if row[a]!=NULL:
            count[1]+=1;count[2]+=parse_amount(row[a])
    # The row parser and mutable counts are no longer needed. Replace
    # accumulators in place, preserving insertion order and null totals.
    del csvrows
    for k,(r,v,s) in result.items():
        result[k]=(r,v,s if v else None)
    return result,n

def summary_table(raw,keys):
    csvrows=parser(raw)
    if next(csvrows,None)!=[*keys,*FIELDS]:raise ValueError("exact summary header")
    result={}
    for index,row in enumerate(csvrows,1):
        if index>MAX_ROWS or len(row)!=len(keys)+3:raise ValueError("summary row budget/schema")
        key=key_tuple(row[:len(keys)])
        if key in result:raise ValueError("duplicate tuple group")
        count,valid=integer(row[-3],COUNT),integer(row[-2],COUNT)
        if not 1<=count<=MAX_ROWS or not 0<=valid<=count:raise ValueError("summary count bounds")
        result[key]=(count,valid,None if row[-1]==NULL else integer(row[-1],TOTAL))
    return result

def validate_source(raw,pin,keys,amount,expected_policy=None):
    digest=hashlib.sha256(raw).hexdigest()
    if not re.fullmatch("[0-9a-f]{64}",pin) or digest!=pin:raise ValueError("approved source pin mismatch")
    policy_pin=policy(keys,amount)
    if expected_policy is not None and expected_policy!=policy_pin:raise ValueError("approved grouping policy pin mismatch")
    values,n=source_table(raw,keys,amount)
    return values,n,digest,policy_pin

def export(raw,pin,keys,amount,out,expected_policy=None):
    a,n,digest,policy_pin=validate_source(raw,pin,keys,amount,expected_policy)
    buffer=io.StringIO(newline="");writer=csv.writer(buffer,lineterminator="\r\n")
    writer.writerow([*keys,*FIELDS])
    for key,(r,v,s) in sorted(a.items()):
        writer.writerow([*key,r,v,NULL if s is None else s])
    data=buffer.getvalue().encode("utf8")
    if summary_table(data,keys)!=a:raise ValueError("generated CSV roundtrip mismatch")
    with Path(out).open("xb") as f:f.write(data)
    return {"exported":True,"source_sha256":digest,"policy_sha256":policy_pin,
            "summary_sha256":hashlib.sha256(data).hexdigest(),"groups":len(a),"rows":n}

def review(raw,summary,pin,keys,amount,expected_policy=None):
    a,n,digest,policy_pin=validate_source(raw,pin,keys,amount,expected_policy);b=summary_table(summary,keys)
    missing=[];different=[]
    for i,(key,expected) in enumerate(a.items()):
        if key not in b:missing.append(i)
        else:
            delta=[label for label,x,y in zip(FIELDS,expected,b[key]) if x!=y]
            if delta:different.append({"source_group_ordinal":i,"fields":delta})
    extra=len(b.keys()-a.keys())
    return {"matched":not(missing or different or extra),"source_sha256":digest,"policy_sha256":policy_pin,
            "summary_sha256":hashlib.sha256(summary).hexdigest(),"source_rows":n,"reported_rows":sum(v[0] for v in b.values()),
            "expected_groups":len(a),"reported_groups":len(b),"missing_group_ordinals":missing,
            "different_groups":different,"unexpected_groups":extra}

def main():
    p=argparse.ArgumentParser(description=__doc__);sub=p.add_subparsers(dest="mode",required=True)
    for mode in ("export","review"):
        cmd=sub.add_parser(mode);cmd.add_argument("source",type=Path);cmd.add_argument("--group-key",action="append",required=True)
        cmd.add_argument("--amount",required=True);cmd.add_argument("--require-source-sha256",required=True);cmd.add_argument("--require-policy-sha256")
        if mode=="export":cmd.add_argument("--out",type=Path,required=True)
        else:cmd.add_argument("summary",type=Path)
    a=p.parse_args()
    try:
        raw=read(a.source)
        r=export(raw,a.require_source_sha256,a.group_key,a.amount,a.out,a.require_policy_sha256) if a.mode=="export" else review(raw,read(a.summary),a.require_source_sha256,a.group_key,a.amount,a.require_policy_sha256)
    except (ValueError,OSError,TypeError,csv.Error,RecursionError):p.exit(2,"grouped table evidence unavailable\n")
    print(json.dumps(r,sort_keys=True));return 0 if a.mode=="export" else int(not r["matched"])
if __name__=="__main__":raise SystemExit(main())
