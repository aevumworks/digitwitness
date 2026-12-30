"""Review exact final rolling membership with an explicit, representable nanosecond boundary."""
import argparse,hashlib,json,re
from pathlib import Path

LOW=-(2**63)+1;HIGH=2**63-1


def ns(s):
    if not isinstance(s,str) or not re.fullmatch(r'0|-?[1-9][0-9]{0,18}',s):raise ValueError('canonical nanosecond decimal string required')
    n=int(s)
    if not LOW<=n<=HIGH:raise ValueError('representable ordinary nanosecond required')
    return n


def _expected_range(plan):
    if not isinstance(plan,dict) or set(plan)!={'index_ns','boundary_ns','direction','closed'}:raise ValueError('explicit final window plan required')
    index=plan['index_ns'];direction=plan['direction'];closed=plan['closed']
    if not isinstance(index,list) or not 1<=len(index)<=100000 or type(direction) is not int or direction not in (-1,1) or closed not in ('left','right','both','neither'):raise ValueError('unsupported window plan')
    far=ns(plan['boundary_ns'])
    far_closed=closed in ('left','both');near_closed=closed in ('right','both')
    first=None;previous=None
    # Validate all timestamps but retain only the monotone boundary ordinal.
    # Compare endpoints directly, without shifting an int64 nanosecond.
    for i,value in enumerate(index):
        x=ns(value)
        if previous is not None and (x-previous)*direction<=0:
            raise ValueError('strict monotone index and positive window required')
        if first is None and ((x-far)*direction>0 or far_closed and x==far):
            first=i
        previous=x
    if (previous-far)*direction<=0:raise ValueError('strict monotone index and positive window required')
    stop=len(index) if near_closed else len(index)-1
    return range(first,stop)


def expected_rows(plan):
    return list(_expected_range(plan))


def review(plan,observed):
    from itertools import pairwise
    expected_range=_expected_range(plan)
    if not isinstance(observed,list) or len(observed)>len(plan['index_ns']) or any(type(x) is not int or not 0<=x<len(plan['index_ns']) for x in observed) or any(a>=b for a,b in pairwise(observed)):raise ValueError('ordered unique observed row ordinals required')
    expected=list(expected_range)
    if expected==observed:
        missing=[];unexpected=[]
    else:
        # Expected ordinals form one contiguous range. Walk the observed
        # sorted roster once to enumerate gaps and out-of-range positions.
        missing=[];unexpected=[];position=expected_range.start
        for x in observed:
            if x not in expected_range:
                unexpected.append(x)
            else:
                missing.extend(range(position,x))
                position=x+1
        missing.extend(range(position,expected_range.stop))
    return {'matches':expected==observed,'expected':expected,'observed':observed,'missing':missing,'unexpected':unexpected,
            'scope':'final_window_membership_at_explicit_ordinary_ns_boundary'}


def load(path,pin=None):
    with Path(path).open('rb') as f:raw=f.read(4*1024*1024+1)
    if len(raw)>4*1024*1024 or (pin is not None and hashlib.sha256(raw).hexdigest()!=pin):raise ValueError('approved JSON evidence unavailable')
    def unique(pairs):
        out={}
        for k,v in pairs:
            if k in out:raise ValueError('duplicate JSON key')
            out[k]=v
        return out
    return json.loads(raw,object_pairs_hook=unique)


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('plan');p.add_argument('observed');p.add_argument('--require-plan-sha256',required=True);a=p.parse_args()
    try:r=review(load(a.plan,a.require_plan_sha256),load(a.observed))
    except (OSError,ValueError,TypeError,KeyError,RecursionError):p.exit(2,'nanosecond membership evidence unavailable\n')
    print(json.dumps(r,sort_keys=True));return int(not r['matches'])
if __name__=='__main__':raise SystemExit(main())
