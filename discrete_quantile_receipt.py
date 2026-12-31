"""Exact Type-1 discrete quantile acceptance with explicit order and null policy."""
import argparse,hashlib,json,re
from fractions import Fraction
from pathlib import Path
from scalar_table_search import read

MAX_ROWS=100000

def integer(v):
    if v is None:return None
    if type(v) is not int or not -(2**63)<=v<2**63:raise ValueError("exact signed integer or null")
    return v

def expected(plan):
    if type(plan) is not dict or set(plan)!={"values","fraction","order"}:
        raise ValueError("explicit quantile contract")
    v,q,order=(plan[k] for k in ("values","fraction","order"))
    if type(v) is not list or len(v)>MAX_ROWS or order not in ("asc","desc"):
        raise ValueError("bounded values and explicit order")
    if type(q) is not str or not re.fullmatch(r"(?:0(?:\.[0-9]{1,18})?|1(?:\.0{1,18})?)",q):
        raise ValueError("exact fraction from zero to one")
    f=Fraction(q);values=sorted((integer(x) for x in v if x is not None),reverse=order=="desc")
    n=len(values)
    if not n:return None
    k=max(0,(f.numerator*n+f.denominator-1)//f.denominator-1)
    return values[k]

def review(plan,observed):
    want=expected(plan)
    if type(observed) is not dict or set(observed)!={"status","value"} or observed["status"] not in ("ok","error"):
        raise ValueError("explicit result or error")
    if observed["status"]=="error":
        if observed["value"] is not None:raise ValueError("error cannot carry successful value")
        return dict(matched=False,expected=want,observed=None,reason="execution_error")
    got=observed["value"]
    if got is not None and type(got) is not int:
        return dict(matched=False,expected=want,observed=None,reason="wrong_value_type")
    integer(got)
    return dict(matched=got==want,expected=want,observed=got,reason="match" if got==want else "wrong_value")

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("plan",type=Path);p.add_argument("observed",type=Path)
    p.add_argument("--plan-sha256",required=True);a=p.parse_args()
    try:
        raw,plan=read(a.plan)
        if hashlib.sha256(raw).hexdigest()!=a.plan_sha256:raise ValueError("approved plan pin")
        _,obs=read(a.observed);r=review(plan,obs)
    except (ValueError,TypeError,OSError,RecursionError,OverflowError):p.exit(2,"quantile evidence unavailable\n")
    print(json.dumps(r,sort_keys=True));return int(not r["matched"])
if __name__=="__main__":raise SystemExit(main())
