"""Exact equal-width assignment for an explicit finite binary64 roster."""

import argparse
import hashlib
import json
import math
from pathlib import Path

MAX_SAMPLES = 100_000
MAX_BINS = 4096
MAX_FILE = 4 * 1024 * 1024
POLICY = "left_closed_final_inclusive_exact_binary64"


def assign(values, bins):
    """Use exact binary64 endpoints; refuse constant or nonfinite domains."""
    if type(bins) is not int or not 1 <= bins <= MAX_BINS:
        raise ValueError("bin count budget")
    if not isinstance(values, list) or not 2 <= len(values) <= MAX_SAMPLES:
        raise ValueError("sample roster budget")
    if any(type(x) is not float or not math.isfinite(x) for x in values):
        raise ValueError("finite binary64 values required")

    def scaled(x):
        # All finite binary64 numbers are integer multiples of 2**-1074.
        numerator, denominator = x.as_integer_ratio()
        return numerator << (1075 - denominator.bit_length())

    lo, hi = scaled(min(values)), scaled(max(values))
    if lo == hi:
        raise ValueError("constant range requires an independent interval policy")
    span = hi - lo
    return [min(bins - 1, ((scaled(x) - lo) * bins) // span) for x in values]


def parse_plan(plan):
    if not isinstance(plan, dict) or set(plan) != {"values","bins"}:
        raise ValueError("expected explicit values and bin count")
    if not isinstance(plan["values"], list) or not 2 <= len(plan["values"]) <= MAX_SAMPLES:
        raise ValueError("sample roster budget")
    values=[]
    for token in plan["values"]:
        if not isinstance(token, str) or len(token)>32:
            raise ValueError("canonical finite float.hex strings required")
        value=float.fromhex(token)
        if not math.isfinite(value) or value.hex()!=token:
            raise ValueError("canonical finite float.hex strings required")
        values.append(value)
    return values,plan["bins"]


def unique(pairs):
    result={}
    for key,value in pairs:
        if key in result:
            raise ValueError("duplicate JSON member")
        result[key]=value
    return result


def invalid_constant(value):
    raise ValueError("nonfinite JSON constant")


def read(path,pin=None):
    with path.open("rb") as stream:
        raw=stream.read(MAX_FILE+1)
    if len(raw)>MAX_FILE or (pin is not None and hashlib.sha256(raw).hexdigest()!=pin):
        raise ValueError("file size or approved digest")
    return json.loads(raw,object_pairs_hook=unique,parse_constant=invalid_constant)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("plan",type=Path)
    p.add_argument("--require-plan-sha256",required=True)
    p.add_argument("--observed",type=Path,help="optional JSON integer-label array")
    a=p.parse_args()
    try:
        values,bins=parse_plan(read(a.plan,a.require_plan_sha256))
        expected=assign(values,bins)
        counts=[0]*bins
        for n in expected:
            counts[n]+=1
        result={"policy":POLICY,"source_sha256":a.require_plan_sha256,"samples":len(values)}
        if a.observed is None:
            result.update(labels=expected,counts=counts)
            status=0
        else:
            observed=read(a.observed)
            if not isinstance(observed,list) or any(type(x) is not int or not 0<=x<bins for x in observed):
                raise ValueError("expected bin labels")
            missing=max(0,len(expected)-len(observed))
            extra=max(0,len(observed)-len(expected))
            different=sum(x!=y for x,y in zip(expected,observed))
            result.update(matched=not(missing or extra or different),missing=missing,extra=extra,different=different)
            status=int(not result["matched"])
    except (OSError,ValueError,OverflowError,TypeError,RecursionError):
        p.exit(2,"equal-width binary64 evidence unavailable\\n")
    print(json.dumps(result,sort_keys=True))
    return status


if __name__=="__main__":
    raise SystemExit(main())
