"""Produce exact finite mixed numeric source pairs; verify before new-file delivery."""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import tempfile

from mixed_numeric_join import MAX_ROWS, MAX_PAIRS, MAX_FILE, read, review


def typed_rows(rows, binary64):
    if type(rows) is not list or len(rows)>MAX_ROWS:
        raise ValueError("row budget")
    seen=set()
    for row in rows:
        if type(row) is not dict or set(row)!={"id","key"}:
            raise ValueError("row fields")
        rid,k=row["id"],row["key"]
        if type(rid) is not str or not rid or len(rid)>256 or rid in seen:
            raise ValueError("source row ID")
        seen.add(rid)
        if binary64:
            if type(k) is not str or len(k)>30:
                raise ValueError("binary64 hex")
            f=float.fromhex(k)
            if not math.isfinite(f) or f.hex()!=k:
                raise ValueError("noncanonical or nonfinite binary64")
            # Finite nonintegral binary64 values cannot equal a signed integer.
            # Do not cast a left int64 to float.
            k=int(f) if f.is_integer() else None
            if k is not None and not -(2**63)<=k<2**63:
                k=None
        elif type(k) is not int or not -(2**63)<=k<2**63:
            raise ValueError("signed int64")
        yield rid,k


def integer_pairs(plan):
    if type(plan) is not dict or set(plan)!={"left","right","how"} or plan["how"] not in ("inner","left"):
        raise ValueError("plan fields")
    # Validate entire roster before delivery; include nonmatching right IDs in
    # validation even though these keys need no hash bucket.
    left=list(typed_rows(plan["left"],False))
    right=list(typed_rows(plan["right"],True))
    index={}
    for rid,key in right:
        if key is not None:
            index.setdefault(key,[]).append(rid)
    total=0
    for lid,key in left:
        matches=index.get(key,[])
        n=len(matches) or int(plan["how"]=="left")
        total+=n
        if total>MAX_PAIRS:
            raise ValueError("pair budget")
        if matches:
            for rid in matches:
                yield lid,rid
        elif n:
            yield lid,None


def stage(plan_path,output_path,pin):
    raw,plan=read(plan_path)
    if hashlib.sha256(raw).hexdigest()!=pin:
        raise ValueError("plan pin")
    target=Path(output_path).absolute()
    with tempfile.TemporaryDirectory(dir=target.parent) as d:
        private=Path(d)/"staged.json"
        count=0
        size=2
        with private.open("wb") as f:
            f.write(b"[")
            for row in integer_pairs(plan):
                record=json.dumps(row,ensure_ascii=True,separators=(",",":")).encode("ascii")
                size+=len(record)+int(count>0)
                if size>MAX_FILE:
                    raise ValueError("output budget")
                if count:
                    f.write(b",")
                f.write(record)
                count+=1
            f.write(b"]")
        delivered,observed=read(private)
        verification=review(plan,observed)  # separate exact rational-key verifier
        if not verification["accepted"]:
            raise ValueError("pair receipt refused staged output")
        after,_=read(plan_path)
        if hashlib.sha256(after).hexdigest()!=pin:
            raise ValueError("source changed")
        os.link(private,target)  # exclusive publication; no replacement
    return dict(verification,source_sha256=pin,output_sha256=hashlib.sha256(delivered).hexdigest())


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("plan",type=Path)
    p.add_argument("output",type=Path)
    p.add_argument("--plan-sha256",required=True)
    a=p.parse_args()
    try:
        result=stage(a.plan,a.output,a.plan_sha256)
    except (OSError,ValueError,TypeError,KeyError,OverflowError,RecursionError):
        print(json.dumps({"accepted":False,"error":"invalid input, changed source or delivery conflict"}))
        return 2
    print(json.dumps(result,sort_keys=True))
    return 0


if __name__=="__main__":
    raise SystemExit(main())
