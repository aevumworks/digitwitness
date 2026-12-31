"""Verify a projected-away field cannot stand in for a later same-named field."""
import argparse,hashlib,json
from pathlib import Path
from collections import Counter
from scalar_table_search import read

MAX_ROWS=100000


def integer(x,nullable=False):
    if x is None and nullable:return None
    if type(x) is not int or not -(2**63)<=x<2**63:raise ValueError("exact signed integer")
    return x


def mapping(rows,field):
    if type(rows) is not list or len(rows)>MAX_ROWS:raise ValueError("bounded table")
    out={}
    for r in rows:
        if type(r) is not dict or set(r)!={"id",field}:raise ValueError("explicit row")
        i=integer(r["id"])
        if i in out:raise ValueError("unique ID")
        out[i]=integer(r[field],True)
    return out


def expected(plan):
    if type(plan) is not dict or set(plan)!={"orders","notes","shipments","wanted"}:
        raise ValueError("explicit source tables")
    orders=mapping(plan["orders"],"status");ship=mapping(plan["shipments"],"status")
    wanted=mapping(plan["wanted"],"expected")
    notes=plan["notes"]
    if type(notes) is not list or len(notes)>MAX_ROWS:raise ValueError("bounded note IDs")
    n=[integer(i) for i in notes]
    if len(set(n))!=len(n):raise ValueError("unique note ID")
    # A unique-key left note join cannot replace or multiply IDs; the
    # projection removes orders.status before shipment status is bound.
    return [[i,ship[i],wanted[i]] for i in sorted(orders)
            if i in ship and i in wanted and ship[i] is not None and wanted[i] is not None and ship[i]==wanted[i]]


def review(plan,observed):
    want=expected(plan)
    if type(observed) is not list or len(observed)>MAX_ROWS:raise ValueError("bounded observed rows")
    for r in observed:
        if type(r) is not list or len(r)!=3:raise ValueError("observed row shape")
        integer(r[0]);integer(r[1],True);integer(r[2],True)
    a=Counter(map(tuple,want));b=Counter(map(tuple,observed))
    def rows(counter):
        return [list(k) for k,v in sorted(counter.items(),key=lambda p:repr(p[0])) for _ in range(v)]
    return dict(matched=a==b,expected=want,missing_rows=rows(a-b),unexpected_rows=rows(b-a))


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("plan",type=Path);p.add_argument("observed",type=Path)
    p.add_argument("--plan-sha256",required=True);a=p.parse_args()
    try:
        raw,plan=read(a.plan)
        if hashlib.sha256(raw).hexdigest()!=a.plan_sha256:raise ValueError("approved plan pin")
        _,obs=read(a.observed);r=review(plan,obs)
    except (ValueError,TypeError,OSError,RecursionError,OverflowError):p.exit(2,"column lineage evidence unavailable\n")
    print(json.dumps(r,sort_keys=True));return int(not r["matched"])
if __name__=="__main__":raise SystemExit(main())
