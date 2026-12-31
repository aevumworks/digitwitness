"""Verify standardization against exact binary64 inputs and rational moments."""
import argparse,hashlib,json,math
from decimal import Decimal,localcontext
from fractions import Fraction
from pathlib import Path
from scalar_table_search import read

MAX_ROWS=512

def binary64(x):
    if type(x) is not str or len(x)>32:raise ValueError("canonical binary64 hex required")
    v=float.fromhex(x)
    if not math.isfinite(v) or v.hex()!=x:raise ValueError("canonical finite binary64 required")
    return v

def validate(plan):
    if type(plan) is not dict or set(plan)!={"values","ddof"}:raise ValueError("explicit sample and ddof")
    v,d=plan["values"],plan["ddof"]
    if type(v) is not list or not 2<=len(v)<=MAX_ROWS or type(d) is not int or not 0<=d<len(v):
        raise ValueError("bounded sample and ddof")
    x=[binary64(i) for i in v]
    if min(x)==max(x):raise ValueError("nonconstant sample required")
    return x,d

def expected(plan):
    x,d=validate(plan);n=len(x)
    v=[Fraction(z) for z in x]
    mean=sum(v)/n; centered=[z-mean for z in v]
    variance=sum(z*z for z in centered)/(n-d)
    with localcontext() as c:
        c.prec=90
        out=[]
        for z in centered:
            squared=z*z/variance
            score=(Decimal(squared.numerator)/Decimal(squared.denominator)).sqrt()
            out.append(float(-score if z<0 else score))
        return out

def scaled_scores(plan):
    """Bounded power-of-two scaling plus pivot-centered moments."""
    x,d=validate(plan)
    _,e=math.frexp(max(abs(z) for z in x))
    scaled=[math.ldexp(z,-e) for z in x]
    pivot=scaled[0];delta=[z-pivot for z in scaled]
    mean=math.fsum(delta)/len(delta)
    centered=[z-mean for z in delta]
    norm=math.hypot(*centered)
    if norm==0:raise ValueError("unavailable scaled variance")
    return [z/norm*math.sqrt(len(x)-d) for z in centered]

def review(plan,observed,atol=1e-10):
    want=expected(plan)
    if type(observed) is not list or len(observed)>MAX_ROWS:raise ValueError("bounded observed vector")
    obs=[None if x is None else binary64(x) for x in observed]
    changed=[i for i,(a,b) in enumerate(zip(want,obs)) if b is None or abs(a-b)>atol]
    return dict(matched=not changed and len(want)==len(obs),changed_indices=changed,
                nonfinite_indices=[i for i,v in enumerate(obs) if v is None],
                missing=max(0,len(want)-len(obs)),extra=max(0,len(obs)-len(want)))

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("plan",type=Path);p.add_argument("observed",type=Path)
    p.add_argument("--plan-sha256",required=True);a=p.parse_args()
    try:
        raw,plan=read(a.plan)
        if hashlib.sha256(raw).hexdigest()!=a.plan_sha256:raise ValueError("approved plan pin")
        _,obs=read(a.observed);r=review(plan,obs)
    except (ValueError,TypeError,OSError,RecursionError,OverflowError):p.exit(2,"z-score evidence unavailable\n")
    print(json.dumps(r,sort_keys=True));return int(not r["matched"])
if __name__=="__main__":raise SystemExit(main())
