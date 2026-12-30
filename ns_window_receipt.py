"""Review exact final rolling membership with an explicit, representable nanosecond boundary."""
import argparse,hashlib,json,re
from pathlib import Path

LOW=-(2**63)+1;HIGH=2**63-1


def ns(s):
    if not isinstance(s,str) or not re.fullmatch(r'0|-?[1-9][0-9]{0,18}',s):raise ValueError('canonical nanosecond decimal string required')
    n=int(s)
    if not LOW<=n<=HIGH:raise ValueError('representable ordinary nanosecond required')
    return n


def expected_rows(plan):
    if not isinstance(plan,dict) or set(plan)!={'index_ns','boundary_ns','direction','closed'}:raise ValueError('explicit final window plan required')
    index=plan['index_ns'];direction=plan['direction'];closed=plan['closed']
    if not isinstance(index,list) or not 1<=len(index)<=100000 or type(direction) is not int or direction not in (-1,1) or closed not in ('left','right','both','neither'):raise ValueError('unsupported window plan')
    ticks=[ns(x) for x in index];far=ns(plan['boundary_ns']);near=ticks[-1]
    if any((b-a)*direction<=0 for a,b in zip(ticks,ticks[1:])) or (near-far)*direction<=0:raise ValueError('strict monotone index and positive window required')
    far_closed=closed in ('left','both');near_closed=closed in ('right','both')
    # Compare endpoints directly. Do not shift a nanosecond or subtract in int64.
    if direction==1:
        return [i for i,x in enumerate(ticks) if (x>far or far_closed and x==far) and (x<near or near_closed and x==near)]
    return [i for i,x in enumerate(ticks) if (x<far or far_closed and x==far) and (x>near or near_closed and x==near)]


def review(plan,observed):
    expected=expected_rows(plan)
    if not isinstance(observed,list) or len(observed)>len(plan['index_ns']) or any(type(x) is not int or not 0<=x<len(plan['index_ns']) for x in observed) or observed!=sorted(set(observed)):raise ValueError('ordered unique observed row ordinals required')
    return {'matches':expected==observed,'expected':expected,'observed':observed,'missing':sorted(set(expected)-set(observed)),'unexpected':sorted(set(observed)-set(expected)),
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
