"""Exact finite integer/binary64 absolute-tolerance comparison and test receipt."""
import argparse
from fractions import Fraction
import hashlib
import json
import math
from pathlib import Path


def scalar(x):
    if type(x) is int and x.bit_length()<=4096:return Fraction(x)
    if type(x) is float and math.isfinite(x):return Fraction.from_float(x)
    raise ValueError('expected finite binary64 or bounded integer')


def within(expected, actual, absolute):
    """No intermediate rounding of a mixed int/float subtraction."""
    limit=scalar(absolute)
    if limit<0:raise ValueError('negative absolute tolerance')
    return abs(scalar(expected)-scalar(actual))<=limit


def review(plan,observed):
    if type(plan) is not list or type(observed) is not list or len(plan)!=len(observed) or len(plan)>100_000:
        raise ValueError('expected complete ordered comparison roster')
    ids=set();bad=[];false_accepts=false_rejects=0
    for p,o in zip(plan,observed):
        if type(p) is not dict or set(p)!={'id','expected','actual','absolute'} or type(p['id']) is not str or not p['id'] or p['id'] in ids or type(o) is not dict or set(o)!={'id','accepted'} or o['id']!=p['id'] or type(o['accepted']) is not bool:
            raise ValueError('comparison identity or declaration invalid')
        ids.add(p['id']);wanted=within(p['expected'],p['actual'],p['absolute'])
        if wanted!=o['accepted']:
            bad.append(dict(id=p['id'],expected=wanted,observed=o['accepted']))
            false_accepts+=o['accepted'];false_rejects+=not o['accepted']
    return dict(comparisons=len(plan),false_accepts=false_accepts,false_rejects=false_rejects,discrepancies=bad,matched=not bad)


def read(path,pin=None):
    with Path(path).open('rb') as f:data=f.read(32*1024*1024+1)
    if len(data)>32*1024*1024 or (pin is not None and hashlib.sha256(data).hexdigest()!=pin):
        raise ValueError('plan digest or byte budget')
    return json.loads(data)


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('plan');p.add_argument('observed');p.add_argument('--plan-sha256',required=True);a=p.parse_args()
    try:r=review(read(a.plan,a.plan_sha256),read(a.observed))
    except (ValueError,TypeError,OSError):p.exit(2,'comparison evidence unavailable\n')
    print(json.dumps(r,sort_keys=True));return int(not r['matched'])
if __name__=='__main__':raise SystemExit(main())
