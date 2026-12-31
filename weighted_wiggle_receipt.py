"""Validate absolute streamgraph boundaries for an approved weighted-wiggle contract."""
import argparse
from fractions import Fraction
import hashlib
import json
import math
from pathlib import Path
from scalar_table_search import read
from stacked_histogram_receipt import ident, number


def expected(plan):
    if type(plan) is not dict or set(plan)!={"columns","layers","absolute_tolerance"}:
        raise ValueError("explicit weighted-wiggle contract")
    columns,layers,t=(plan[k] for k in ("columns","layers","absolute_tolerance"))
    if (type(columns) is not list or not 1<=len(columns)<=512 or type(layers) is not list
            or not 1<=len(layers)<=64 or len(columns)*len(layers)>8192):
        raise ValueError("bounded nonempty streamgraph")
    cols=[ident(x) for x in columns]
    if len(set(cols))!=len(cols):
        raise ValueError("distinct column IDs")
    tol=number(t)
    if not 0<=tol<=Fraction(1,100):
        raise ValueError("absolute tolerance at most 0.01")
    ids=[]; values=[]
    for layer in layers:
        if type(layer) is not dict or set(layer)!={"id","values"}:
            raise ValueError("layer shape")
        ids.append(ident(layer["id"]))
        row=layer["values"]
        if type(row) is not list or len(row)!=len(cols) or any(type(v) is not int or not 0<=v<=1_000_000 for v in row):
            raise ValueError("bounded nonnegative exact integer layer")
        values.append(row)
    if len(set(ids))!=len(ids):
        raise ValueError("distinct layer IDs")
    center=Fraction(0); result={}
    for j,col in enumerate(cols):
        total=sum(row[j] for row in values)
        if j:
            # The upper mass at the midpoint of a layer determines how its
            # change shifts the center. This uses exact rational operations.
            upper_mass=total
            for row in values:
                upper_mass-=row[j]
                weight=Fraction(2*upper_mass+row[j],2*total) if total else Fraction(0)
                center+=(weight-Fraction(1,2))*(row[j]-row[j-1])
        lower=center-Fraction(total,2)
        for layer,row in zip(ids,values):
            upper=lower+row[j]
            result[layer,col]=(lower,upper)
            lower=upper
    return result,tol


def finite_hex(value):
    if type(value) is not str or len(value)>32:
        raise ValueError("binary64 hexadecimal token required")
    v=float.fromhex(value)
    if not math.isfinite(v) or v.hex()!=value:
        raise ValueError("canonical finite binary64 token")
    return Fraction.from_float(v)


def review(plan,observed):
    want,tol=expected(plan)
    if type(observed) is not list or len(observed)>8192:
        raise ValueError("bounded observed geometry roster")
    actual={};duplicates=0
    for row in observed:
        if type(row) is not dict or set(row)!={"layer","column","lower_hex","upper_hex"}:
            raise ValueError("observed band")
        k=(ident(row["layer"]),ident(row["column"]))
        v=(finite_hex(row["lower_hex"]),finite_hex(row["upper_hex"]))
        if k in actual:
            duplicates+=1
        else:
            actual[k]=v
    shared=want.keys()&actual.keys()
    changed=sorted(k for k in shared if any(abs(a-b)>tol for a,b in zip(want[k],actual[k])))
    thickness=sorted(k for k in shared if abs((want[k][1]-want[k][0])-(actual[k][1]-actual[k][0]))>tol)
    missing=sorted(want.keys()-actual.keys()); extra=sorted(actual.keys()-want.keys())
    negative=sorted(k for k,(a,b) in actual.items() if a>b)
    ids=lambda keys:[list(k) for k in keys]
    return {"matched":not(changed or thickness or missing or extra or negative or duplicates),
            "expected_bands":len(want),"observed_bands":len(observed),"changed_bands":ids(changed),
            "wrong_thickness_bands":ids(thickness),"missing_bands":ids(missing),"extra_bands":ids(extra),
            "inverted_bands":ids(negative),"duplicate_occurrences":duplicates}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("plan",type=Path);p.add_argument("observed",type=Path)
    p.add_argument("--plan-sha256",required=True);a=p.parse_args()
    try:
        raw,plan=read(a.plan)
        if hashlib.sha256(raw).hexdigest()!=a.plan_sha256:
            raise ValueError("approved plan digest")
        _,observed=read(a.observed)
        result=review(plan,observed)
    except (ValueError,TypeError,OSError,RecursionError,OverflowError):
        p.exit(2,"weighted-wiggle evidence unavailable\n")
    print(json.dumps(result,sort_keys=True));return int(not result["matched"])
if __name__=="__main__":raise SystemExit(main())
