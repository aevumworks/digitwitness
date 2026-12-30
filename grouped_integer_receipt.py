"""Exact group coverage, row/non-null counts and integer totals for a pinned CSV."""
import argparse
import csv
import hashlib
import io
import json
import math
from fractions import Fraction
from pathlib import Path
import re

MAX_BYTES=4*1024*1024
MAX_ROWS=100000
NULL=r"\N"
INTEGER=re.compile(r"(?:0|-?[1-9][0-9]{0,39})\Z")
TOTAL=re.compile(r"(?:0|-?[1-9][0-9]{0,45})\Z")
COUNT=re.compile(r"(?:0|[1-9][0-9]{0,5})\Z")

def rows(raw,header):
    if len(raw)>MAX_BYTES:raise ValueError("CSV byte budget")
    parser=csv.reader(io.StringIO(raw.decode("utf8"),newline=""),strict=True)
    if next(parser,None)!=header:raise ValueError("exact CSV schema")
    for n,row in enumerate(parser,1):
        if n>MAX_ROWS or len(row)!=len(header) or len(row[0])>256 or "\x00" in row[0]:
            raise ValueError("bounded CSV row")
        yield row

def integer(token,pattern):
    if not pattern.fullmatch(token):raise ValueError("canonical decimal required")
    return int(token)

def aggregate(raw):
    result={};n=0
    for key,value in rows(raw,["group","amount"]):
        if key not in result:result[key]=[0,0,0]
        r=result[key];r[0]+=1;n+=1
        if value!=NULL:r[1]+=1;r[2]+=integer(value,INTEGER)
    return {key:(count,valid,total if valid else None) for key,(count,valid,total) in result.items()},n

def mean_token(value):
    if value==NULL:return None
    if len(value)>32:raise ValueError("bounded binary64 hex")
    number=float.fromhex(value)
    if not math.isfinite(number) or number.hex()!=value:raise ValueError("canonical finite binary64 hex")
    return value

def observed(raw,include_mean=False):
    result={}
    header=["group","row_count","value_count","amount_sum"]+(["amount_mean_f64"] if include_mean else [])
    for row in rows(raw,header):
        key,count,valid,total=row[:4]
        if key in result:raise ValueError("duplicate output group")
        count,valid=integer(count,COUNT),integer(valid,COUNT)
        if not 1<=count<=MAX_ROWS or not 0<=valid<=count:raise ValueError("group count shape")
        result[key]=(count,valid,None if total==NULL else integer(total,TOTAL))
        if include_mean:result[key]+=(mean_token(row[4]),)
    return result

def review(source_raw,summary_raw,pin,include_mean=False):
    digest=hashlib.sha256(source_raw).hexdigest()
    if not re.fullmatch("[0-9a-f]{64}",pin) or pin!=digest:raise ValueError("approved source pin mismatch")
    a,n=aggregate(source_raw);b=observed(summary_raw,include_mean)
    fields=("row_count","value_count","amount_sum")
    if include_mean:
        fields+=("amount_mean_f64",)
        a={key:(count,valid,total,None if not valid else float(Fraction(total,valid)).hex()) for key,(count,valid,total) in a.items()}
    missing=[];different=[]
    for ordinal,(key,want) in enumerate(a.items()):
        if key not in b:missing.append(ordinal)
        else:
            changes=[f for f,x,y in zip(fields,want,b[key]) if x!=y]
            if changes:different.append({"source_group_ordinal":ordinal,"fields":changes})
    unexpected=len(b.keys()-a.keys())
    return {"matched":not(missing or different or unexpected),"source_sha256":digest,
            "summary_sha256":hashlib.sha256(summary_raw).hexdigest(),"source_rows":n,
            "reported_rows":sum(v[0] for v in b.values()),"expected_groups":len(a),"reported_groups":len(b),
            "missing_group_ordinals":missing,"different_groups":different,"unexpected_groups":unexpected,
            "scope":"exact string groups, explicit null token, integer aggregation; no raw group labels or member values"+("; mean is correctly rounded binary64 (hex), null for zero contributors" if include_mean else "")}

def read(path):
    with path.open("rb") as f:return f.read(MAX_BYTES+1)
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("source",type=Path);p.add_argument("summary",type=Path);p.add_argument("--require-source-sha256",required=True);p.add_argument("--include-mean",action="store_true");a=p.parse_args()
    try:result=review(read(a.source),read(a.summary),a.require_source_sha256,a.include_mean)
    except (OSError,ValueError,TypeError,csv.Error,RecursionError,OverflowError):p.exit(2,"grouped integer evidence unavailable\n")
    print(json.dumps(result,sort_keys=True));return int(not result["matched"])
if __name__=="__main__":raise SystemExit(main())
