"""Validate a global numeric extremum against an independently pinned array."""
import argparse
import hashlib
import json
import math
from pathlib import Path

LIMIT = 200_000


def numeric(value):
    if type(value) is int or type(value) is float and math.isfinite(value):
        return value
    if value in ("+inf", "-inf"):
        return float(value)
    raise ValueError("values must be real numbers, null, or signed infinity strings")


def expected(case):
    dims = case["dimensions"]
    values = case["values"]
    mode = case["mode"]
    if not isinstance(dims,list) or not 1 <= len(dims) <= 8 or mode not in ("min", "max"):
        raise ValueError("require 1–8 dimensions and min/max mode")
    names = []
    shape = []
    for dim in dims:
        name, labels = dim["name"], dim["labels"]
        if type(name) is not str or not name or name in names or not isinstance(labels,list):
            raise ValueError("require unique named dimensions and label lists")
        if any(type(v) not in (int,str) for v in labels):
            raise ValueError("labels must be integer or string")
        names.append(name)
        shape.append(len(labels))
    count = math.prod(shape)
    if not isinstance(values,list) or count != len(values) or count > LIMIT:
        raise ValueError("source array size/shape mismatch")
    best = None
    best_number = None
    for i, value in enumerate(values):
        if value is None:
            continue
        n = numeric(value)
        if best is None or (n < best_number if mode == "min" else n > best_number):
            best, best_number = i, n
    if best is None:
        return None
    offset = best
    indices = []
    for length in reversed(shape):
        offset, index = divmod(offset,length)
        indices.append(index)
    indices.reverse()
    return {"value":values[best], "coordinates":[
        {"dimension":name,"position":i,"label":dim["labels"][i]}
        for name,i,dim in zip(names,indices,dims)
    ]}


def matches(a,b):
    # Exact type and ordered identity; Python's True == 1 is not accepted.
    if type(a) is not type(b):
        return False
    if isinstance(a,dict):
        return a.keys()==b.keys() and all(matches(a[k],b[k]) for k in a)
    if isinstance(a,list):
        return len(a)==len(b) and all(matches(x,y) for x,y in zip(a,b))
    return a==b


def unique(pairs):
    d={}
    for k,v in pairs:
        if k in d:
            raise ValueError("duplicate JSON key")
        d[k]=v
    return d


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("plan",type=Path)
    ap.add_argument("observed",type=Path)
    ap.add_argument("--plan-sha256",required=True)
    args=ap.parse_args()
    raw=args.plan.read_bytes()
    if hashlib.sha256(raw).hexdigest()!=args.plan_sha256:
        ap.error("approved plan digest mismatch")
    plan=json.loads(raw,object_pairs_hook=unique)
    output=json.loads(args.observed.read_bytes(),object_pairs_hook=unique)
    if not isinstance(plan,dict) or not plan or not isinstance(output,dict) or plan.keys()!=output.keys():
        ap.error("case roster mismatch")
    results={}
    for k,v in plan.items():
        reference=expected(v)
        results[k]={"accepted":matches(reference,output[k]),"expected":reference}
    print(json.dumps(results,ensure_ascii=True,sort_keys=True,indent=2,allow_nan=False))
    return 0 if all(r["accepted"] for r in results.values()) else 1


if __name__=="__main__":
    raise SystemExit(main())
