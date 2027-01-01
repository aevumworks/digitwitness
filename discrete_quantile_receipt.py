"""Exact Type-1 discrete quantile acceptance with explicit order and null policy."""
import argparse,hashlib,json,re
from fractions import Fraction
from pathlib import Path
from scalar_table_search import read

MAX_ROWS=100000
MAX_QUERIES=4096

def integer(v):
    if v is None:return None
    if type(v) is not int or not -(2**63)<=v<2**63:raise ValueError("exact signed integer or null")
    return v

def fraction(q):
    if type(q) is not str or not re.fullmatch(r"(?:0(?:\.[0-9]{1,18})?|1(?:\.0{1,18})?)",q):
        raise ValueError("exact fraction from zero to one")
    return Fraction(q)

def rank(n,f):
    return max(0,(f.numerator*n+f.denominator-1)//f.denominator-1)

def expected(plan):
    if type(plan) is not dict or set(plan)!={"values","fraction","order"}:
        raise ValueError("explicit quantile contract")
    v,q,order=(plan[k] for k in ("values","fraction","order"))
    if type(v) is not list or len(v)>MAX_ROWS or order not in ("asc","desc"):
        raise ValueError("bounded values and explicit order")
    f=fraction(q);values=sorted((integer(x) for x in v if x is not None),reverse=order=="desc")
    n=len(values)
    if not n:return None
    return values[rank(n,f)]

def _review_value(want,observed):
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

def review(plan,observed):
    return _review_value(expected(plan),observed)

def query_id(value):
    if type(value) is not str or not 1<=len(value)<=256 or not value.strip() or any(0xd800<=ord(c)<=0xdfff for c in value):
        raise ValueError("explicit nonempty query identity")
    return value

def expected_batch(plan):
    """Sort the approved values once; query ranks use exact rational arithmetic."""
    if type(plan) is not dict or set(plan)!={"values","queries"}:
        raise ValueError("explicit batch quantile contract")
    v,queries=plan["values"],plan["queries"]
    if type(v) is not list or len(v)>MAX_ROWS or type(queries) is not list or not 1<=len(queries)<=MAX_QUERIES:
        raise ValueError("bounded values and query roster")
    seen=set();parsed=[]
    for query in queries:
        if type(query) is not dict or set(query)!={"id","fraction","order"} or query["order"] not in ("asc","desc"):
            raise ValueError("explicit query identity, fraction and order")
        ident=query_id(query["id"])
        if ident in seen:raise ValueError("duplicate query")
        seen.add(ident);parsed.append((ident,fraction(query["fraction"]),query["order"]))
    values=sorted(integer(x) for x in v if x is not None)
    n=len(values)
    return {ident:(None if not n else values[rank(n,f) if order=="asc" else n-1-rank(n,f)])
            for ident,f,order in parsed}

def review_batch(plan,observed):
    wants=expected_batch(plan)
    if type(observed) is not dict or len(observed)>MAX_QUERIES:
        raise ValueError("observed result map by query identity")
    for ident,value in observed.items():
        query_id(ident)
        if ident not in wants:
            _review_value(None,value) # still validate the unexpected result shape
    results=[]
    for ident,want in wants.items():
        row=(_review_value(want,observed[ident]) if ident in observed else
             dict(matched=False,expected=want,observed=None,reason="missing_result"))
        results.append(dict(id=ident,**row))
    unexpected=sorted(set(observed)-wants.keys())
    return dict(matched=not unexpected and all(r["matched"] for r in results),
                results=results,unexpected=unexpected)

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("plan",type=Path);p.add_argument("observed",type=Path)
    p.add_argument("--plan-sha256",required=True);p.add_argument("--batch",action="store_true",help="Review a named query roster against one approved value array.");a=p.parse_args()
    try:
        raw,plan=read(a.plan)
        if hashlib.sha256(raw).hexdigest()!=a.plan_sha256:raise ValueError("approved plan pin")
        _,obs=read(a.observed);r=(review_batch if a.batch else review)(plan,obs)
    except (ValueError,TypeError,OSError,RecursionError,OverflowError):p.exit(2,"quantile evidence unavailable\n")
    print(json.dumps(r,sort_keys=True));return int(not r["matched"])
if __name__=="__main__":raise SystemExit(main())
