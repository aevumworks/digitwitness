"""Review violin artist summary positions against approved explicit valid samples."""
import math
from fractions import Fraction

FIELDS=("minimum","maximum","mean","median","body_min","body_max")


def expected(rows):
    if not isinstance(rows,list) or not 1<=len(rows)<=64:
        raise ValueError("bounded series roster")
    out=[]
    for row in rows:
        if (not isinstance(row,list) or not 1<=len(row)<=100000 or
            any(v is not None and (type(v) is not int or abs(v)>10**9) for v in row)):
            raise ValueError("bounded integer or null samples")
        ordered=sorted(v for v in row if v is not None)
        n=len(ordered)
        if n<2 or ordered[0]==ordered[-1]:
            raise ValueError("nondegenerate valid samples required")
        median=Fraction(ordered[(n-1)//2]+ordered[n//2],2)
        out.append({"minimum":ordered[0],"maximum":ordered[-1],
                    "mean":float(Fraction(sum(ordered),n)),"median":float(median),
                    "body_min":ordered[0],"body_max":ordered[-1]})
    return out


def review(rows,observed):
    want=expected(rows)
    if not isinstance(observed,list) or len(want)!=len(observed):
        raise ValueError("artist roster mismatch")
    bad=[]
    for i,(ref,item) in enumerate(zip(want,observed)):
        if not isinstance(item,dict) or set(item)!=set(FIELDS) or any(v is not None and (type(v) not in (int,float) or not math.isfinite(v)) for v in item.values()):
            raise ValueError("finite explicit artist coordinates or null required")
        changed=[k for k in FIELDS if item[k] is None or not math.isclose(ref[k],item[k],rel_tol=0,abs_tol=1e-9)]
        if changed:bad.append({"series":i,"fields":changed})
    return {"accepted":not bad,"series":len(want),"affected":bad}


def main():
    import argparse,hashlib,json
    from pathlib import Path
    from scalar_table_search import read
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("plan",type=Path);p.add_argument("observed",type=Path);p.add_argument("--plan-sha256",required=True)
    a=p.parse_args()
    try:
        raw,rows=read(a.plan)
        if hashlib.sha256(raw).hexdigest()!=a.plan_sha256:raise ValueError("approved plan pin")
        _,observed=read(a.observed)
        result=review(rows,observed)
    except (ValueError,TypeError,OSError,RecursionError,OverflowError):
        p.exit(2,"violin evidence unavailable\n")
    print(json.dumps(result,sort_keys=True));return int(not result["accepted"])


if __name__=="__main__":raise SystemExit(main())
