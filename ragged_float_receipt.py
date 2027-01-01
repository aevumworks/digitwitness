"""Exact independent length and Float64 value review for ordered list columns."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import struct


def checked_rows(rows):
    if type(rows) is not list or len(rows)>100_000:
        raise ValueError('expected bounded list of rows')
    count=0
    for row in rows:
        if row is None:
            continue
        if type(row) is not list:
            raise ValueError('expected list or null row')
        count+=len(row)
        if count>1_000_000:
            raise ValueError('too many cells')
        for cell in row:
            if cell is not None and (type(cell) is not float or not math.isfinite(cell)):
                raise ValueError('expected finite binary64 number or null cell')
    return rows


def equal_cell(a,b):
    return (a is b) if a is None or b is None else struct.pack('>d',a)==struct.pack('>d',b)


def review(approved, actual):
    a=checked_rows(approved);b=checked_rows(actual)
    null_diffs=[]; length_diffs=[]; value_diffs=[]
    for row,(left,right) in enumerate(zip(a,b)):
        if left is None or right is None:
            if left is not right:null_diffs.append(row)
            continue
        if len(left)!=len(right):length_diffs.append([row,len(left),len(right)])
        for col,(x,y) in enumerate(zip(left,right)):
            if not equal_cell(x,y):value_diffs.append([row,col])
    ok=len(a)==len(b) and not (null_diffs or length_diffs or value_diffs)
    return dict(ok=ok,approved_rows=len(a),actual_rows=len(b),null_rows=null_diffs,
                length_differences=length_diffs,value_differences=value_diffs)


def read(path,pin=None):
    with Path(path).open('rb') as f:data=f.read(16*1024*1024+1)
    if len(data)>16*1024*1024 or (pin is not None and hashlib.sha256(data).hexdigest()!=pin):
        raise ValueError('input size or approved SHA-256 mismatch')
    return json.loads(data)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('approved');p.add_argument('actual');p.add_argument('--approved-sha256',required=True)
    args=p.parse_args()
    try:r=review(read(args.approved,args.approved_sha256),read(args.actual))
    except (ValueError,OSError,TypeError) as exc:
        p.exit(2,f'{exc}\n')
    print(json.dumps(r,sort_keys=True));return 0 if r['ok'] else 1

if __name__=='__main__':raise SystemExit(main())
