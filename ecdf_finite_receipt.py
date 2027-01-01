"""Check an unweighted standard ECDF against its finite input population."""
import argparse,json
from collections import Counter
from decimal import Decimal
from fractions import Fraction
from pathlib import Path

def finite(v):
    if isinstance(v,bool) or not isinstance(v,(int,float,str,Decimal)):raise ValueError("finite decimal required")
    try:d=Decimal(str(v))
    except ArithmeticError as e:raise ValueError("invalid decimal") from e
    if not d.is_finite() or abs(d)>Decimal("1e18") or abs(d.as_tuple().exponent)>100:
        raise ValueError("decimal outside finite scope")
    return Fraction(d)

def review(source,trace_x,trace_y,norm):
    if norm not in ("probability","percent","count"):raise ValueError("unknown normalization")
    if not isinstance(source,list) or not 1<=len(source)<=100000 or not isinstance(trace_x,list) or not isinstance(trace_y,list) or len(trace_x)!=len(trace_y) or len(trace_x)>100000:
        raise ValueError("bounded aligned rosters required")
    counts=Counter(finite(v) for v in source if v is not None)
    n=sum(counts.values())
    if not n:raise ValueError("at least one finite observation required")
    scale=Fraction(1,n) if norm=="probability" else Fraction(100,n) if norm=="percent" else Fraction(1)
    # Ties can be represented by duplicate x steps; their final level must agree.
    expected={};total=0
    for x,c in sorted(counts.items()):
        total+=c;expected[x]=total*scale
    got={};issues=[];missing=0;prev_x=None;prev_y=None
    tol=Fraction(1,10**10)
    for x,y in zip(trace_x,trace_y):
        if x is None:missing+=1;continue
        x,y=finite(x),finite(y)
        if prev_x is not None and x<prev_x:issues.append("coordinate_order")
        if prev_y is not None and y+tol<prev_y:issues.append("cumulative_order")
        if y<0 or y>n*scale+tol:issues.append("range")
        if x not in expected:issues.append("unexpected_coordinate")
        if x in expected and y>expected[x]+tol:issues.append("tie_overshoot")
        got[x]=y;prev_x=x;prev_y=y
    if set(got)!=set(expected):issues.append("coordinate_roster")
    wrong=sum(x not in got or abs(got[x]-y)>tol for x,y in expected.items())
    if wrong:issues.append("cumulative_levels")
    return {"matches":not issues and not missing,"finite_levels_match":not issues,"missing_trace_coordinates":missing,
            "finite_observations":n,"distinct_coordinates":len(expected),"wrong_levels":wrong,"issues":sorted(set(issues))}

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("input",type=Path);a=p.parse_args()
    try:
        d=json.loads(a.input.read_text(encoding="utf8"),parse_float=Decimal)
        if not isinstance(d,dict):raise ValueError("object required")
        r=review(**d);print(json.dumps(r,indent=2));return int(not r["matches"])
    except (ValueError,TypeError,KeyError,OSError) as e:
        print(json.dumps({"error":str(e)}));return 2
if __name__=="__main__":raise SystemExit(main())
