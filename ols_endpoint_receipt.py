"""Compare an ordinary full-rank integer-design OLS endpoint independently."""
import argparse
import json
from decimal import Decimal
from fractions import Fraction
from pathlib import Path

def exact_endpoint(x, y):
    if not isinstance(x, list) or not 1 <= len(x) <= 128 or not isinstance(x[0],list):
        raise ValueError("expected 1..128 design rows")
    p=len(x[0])
    if not 1 <= p <= min(len(x),16) or not isinstance(y,list) or len(y)!=len(x):
        raise ValueError("expected 1..16 columns and one response per row")
    if any(not isinstance(r,list) or len(r)!=p for r in x):
        raise ValueError("ragged design")
    if any(type(v) is not int or abs(v)>10**9 for r in x for v in r) or any(type(v) is not int or abs(v)>10**9 for v in y):
        raise ValueError("bounded integer design and response required")
    # Exact normal equations; elimination over rational numbers avoids
    # floating-point normal-equation conditioning for these small inputs.
    a=[[Fraction(sum(r[i]*r[j] for r in x)) for j in range(p)]+
       [Fraction(sum(r[i]*v for r,v in zip(x,y)))] for i in range(p)]
    for i in range(p):
        k=next((k for k in range(i,p) if a[k][i]),None)
        if k is None: raise ValueError("design does not have full column rank")
        a[i],a[k]=a[k],a[i]
        v=a[i][i]; a[i]=[q/v for q in a[i]]
        for j in range(p):
            if j==i: continue
            v=a[j][i]; a[j]=[u-v*w for u,w in zip(a[j],a[i])]
    return [r[-1] for r in a]

def number(v):
    if isinstance(v,bool) or not isinstance(v,(int,Decimal,float,str)):
        raise ValueError("expected finite decimal coefficient")
    try:
        d=Decimal(str(v))
        if not d.is_finite() or abs(d)>Decimal("1e18") or abs(d.as_tuple().exponent)>100:
            raise ValueError("coefficient outside finite decimal bounds")
        return Fraction(d)
    except (ArithmeticError,ValueError) as e: raise ValueError("invalid coefficient") from e

def review(x,y,observed,atol="1e-8",rtol="1e-8"):
    want=exact_endpoint(x,y)
    if not isinstance(observed,list) or len(observed)!=len(want):
        raise ValueError("coefficient roster differs from input columns")
    a,r=number(atol),number(rtol)
    if a<0 or r<0:raise ValueError("tolerances must be nonnegative")
    mismatches=[]
    for i,(v,w) in enumerate(zip(observed,want)):
        q=number(v)
        if abs(q-w)>a+r*abs(w):
            mismatches.append({"column":i,"expected":str(w),"observed":str(v)})
    return {"matches":not mismatches,"columns":len(want),"expected":[str(w) for w in want],"mismatches":mismatches}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("input",type=Path)
    p.add_argument("--atol",default="1e-8");p.add_argument("--rtol",default="1e-8")
    args=p.parse_args()
    try:
        with args.input.open(encoding="utf-8") as f: data=json.load(f,parse_float=Decimal)
        if not isinstance(data,dict): raise ValueError("object required")
        result=review(data["x"],data["y"],data["observed"],args.atol,args.rtol)
        print(json.dumps(result,indent=2));return int(not result["matches"])
    except (OSError,ValueError,KeyError,TypeError) as e:
        print(json.dumps({"error":str(e)}));return 2
if __name__=="__main__":raise SystemExit(main())
