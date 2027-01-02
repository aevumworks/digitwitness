"""Read-only exact finite int64/binary64 join identity receipt."""
import argparse
from collections import Counter
from fractions import Fraction
import hashlib
import json
import math
from pathlib import Path

MAX_ROWS = 100_000
MAX_PAIRS = 1_000_000
MAX_FILE = 32*1024*1024


def unique(pairs):
    d={}
    for k,v in pairs:
        if k in d:
            raise ValueError("duplicate JSON field")
        d[k]=v
    return d


def read(path):
    with Path(path).open("rb") as f:
        raw=f.read(MAX_FILE+1)
    if len(raw)>MAX_FILE:
        raise ValueError("file budget")
    return raw, json.loads(raw,object_pairs_hook=unique)


def exact_key(value, kind):
    """Canonical numerical equality, not stringification of a rounded decimal."""
    if kind=="int":
        if type(value) is not int or not -(2**63)<=value<2**63:
            raise ValueError("expected signed int64")
        return str(value)
    if kind=="float":
        if type(value) is not str or len(value)>30:
            raise ValueError("expected canonical binary64 hex string")
        f=float.fromhex(value)
        if not math.isfinite(f) or f.hex()!=value:
            raise ValueError("noncanonical or nonfinite binary64")
        return str(Fraction(f))
    raise ValueError("unknown key kind")


def parse_rows(rows,kind):
    if type(rows) is not list or len(rows)>MAX_ROWS:
        raise ValueError("row budget")
    seen=set()
    for r in rows:
        if type(r) is not dict or set(r)!={"id","key"}:
            raise ValueError("row fields")
        rid=r["id"]
        if type(rid) is not str or not rid or len(rid)>256 or rid in seen:
            raise ValueError("source row ID")
        seen.add(rid)
        yield rid,exact_key(r["key"],kind)


def pairs(plan):
    if type(plan) is not dict or set(plan)!={"left","right","how"} or plan["how"] not in ("inner","left"):
        raise ValueError("plan fields")
    left=list(parse_rows(plan["left"],"int"))
    right=list(parse_rows(plan["right"],"float"))
    index={}
    for rid,k in right:
        index.setdefault(k,[]).append(rid)
    total=0
    for rid,k in left:
        matches=index.get(k,[])
        n=len(matches) or int(plan["how"]=="left")
        total+=n
        if total>MAX_PAIRS:
            raise ValueError("pair budget")
        if matches:
            for rr in matches:
                yield rid,rr
        elif n:
            yield rid,None


def review(plan, observed):
    target=Counter(pairs(plan))
    if type(observed) is not list or len(observed)>MAX_PAIRS:
        raise ValueError("observed pair budget")
    actual=Counter()
    for p in observed:
        if (type(p) is not list or len(p)!=2 or type(p[0]) is not str
                or (p[1] is not None and type(p[1]) is not str)
                or len(p[0])>256 or (p[1] is not None and len(p[1])>256)):
            raise ValueError("observed pair fields")
        actual[tuple(p)]+=1
    missing=sum((target-actual).values())
    extra=sum((actual-target).values())
    return dict(accepted=not missing and not extra,expected_pairs=sum(target.values()),
                observed_pairs=sum(actual.values()),missing=missing,extra=extra)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("plan",type=Path)
    p.add_argument("observed",type=Path)
    p.add_argument("--plan-sha256",required=True)
    args=p.parse_args()
    try:
        raw,plan=read(args.plan)
        if hashlib.sha256(raw).hexdigest()!=args.plan_sha256:
            raise ValueError("plan pin")
        _,actual=read(args.observed)
        r=review(plan,actual)
    except (OSError,ValueError,TypeError,KeyError,OverflowError,RecursionError):
        print(json.dumps({"accepted":False,"error":"invalid evidence"}))
        return 2
    print(json.dumps(r,sort_keys=True))
    return int(not r["accepted"])


if __name__=="__main__":
    raise SystemExit(main())
