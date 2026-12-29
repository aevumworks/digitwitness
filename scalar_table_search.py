"""Literal search over explicitly selected scalar display text, with stable row IDs."""
import argparse
from datetime import date
from decimal import Decimal
import hashlib
import json
from pathlib import Path
from uuid import UUID

MAX_ROWS=100000
MAX_BYTES=8*1024*1024
MAX_COLS=64

def display_scalar(value):
    """Narrow type whitelist; never call arbitrary objects' string conversion."""
    typ=type(value)
    if value is None:return None
    if typ is str:return value
    if typ is int:return str(value) if -(2**63)<=value<=2**64-1 else None
    if typ is bool:return "true" if value else "false"
    if typ is date:return value.isoformat()
    if typ is Decimal:return str(value) if value.is_finite() else None
    if typ is UUID:return str(value)
    return None

def select(plan):
    if type(plan) is not dict or set(plan)!={"query","columns","rows"}:
        raise ValueError("explicit query/columns/rows")
    q,cols,rows=(plan[x] for x in ("query","columns","rows"))
    if (type(q) is not str or not 1<=len(q)<=4096 or type(cols) is not list or not 1<=len(cols)<=MAX_COLS
        or any(type(c) is not str or not 1<=len(c)<=256 for c in cols) or len(set(cols))!=len(cols)
        or type(rows) is not list or len(rows)>MAX_ROWS):raise ValueError("bounded literal search")
    seen=set();result=[];needle=q.casefold()
    for row in rows:
        if type(row) is not dict or set(row)!={"id","display"}:raise ValueError("row shape")
        ident,values=row["id"],row["display"]
        if type(ident) is not str or not 1<=len(ident)<=256 or ident in seen:raise ValueError("unique row ID required")
        seen.add(ident)
        if type(values) is not list or len(values)!=len(cols) or any(v is not None and (type(v) is not str or len(v)>32768) for v in values):
            raise ValueError("explicit scalar display strings or null")
        if any(v is not None and needle in v.casefold() for v in values):result.append(ident)
    return result

def review(plan,observed):
    expected=select(plan)
    if type(observed) is not list or len(observed)>MAX_ROWS or any(type(x) is not str or not 1<=len(x)<=256 for x in observed):raise ValueError("observed row IDs")
    a,b=set(expected),set(observed)
    return {"matched":expected==observed,"expected_count":len(expected),"observed_count":len(observed),
            "missing_rows":len(a-b),"extra_rows":len(b-a),"duplicates":len(observed)-len(b),
            "wrong_order_positions":[i for i,(x,y) in enumerate(zip(expected,observed),1) if x!=y]}

def read(path):
    with path.open("rb") as f:raw=f.read(MAX_BYTES+1)
    if len(raw)>MAX_BYTES:raise ValueError("byte budget")
    def unique(pairs):
        out={}
        for k,v in pairs:
            if k in out:raise ValueError("duplicate key")
            out[k]=v
        return out
    return raw,json.loads(raw.decode("utf8"),object_pairs_hook=unique)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("plan",type=Path);p.add_argument("observed",type=Path);p.add_argument("--plan-sha256",required=True);a=p.parse_args()
    try:
        raw,plan=read(a.plan)
        if hashlib.sha256(raw).hexdigest()!=a.plan_sha256:raise ValueError("approved plan pin")
        _,obs=read(a.observed);r=review(plan,obs)
    except (ValueError,OSError,TypeError,RecursionError):p.exit(2,"search evidence unavailable\n")
    print(json.dumps(r,sort_keys=True));return int(not r["matched"])
if __name__=="__main__":raise SystemExit(main())
