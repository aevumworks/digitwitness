"""Check a trusted Parquet filter result against an independently pinned row roster."""
import argparse
import hashlib
import json
from pathlib import Path
import re

MAX_SOURCE=32*1024*1024
MAX_PLAN=1024*1024
MAX_ROWS=100000


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def unique(pairs):
    result={}
    for k,v in pairs:
        if k in result:raise ValueError("duplicate JSON member")
        result[k]=v
    return result


def bad_constant(_):
    raise ValueError("non-JSON constant")


def field_name(v):
    return type(v) is str and 0<len(v)<=256


def literal(v):
    return ((type(v) is int and -(2**63)<=v<2**63) or
            (type(v) is str and len(v)<=4096))


def ids(values):
    if type(values) is not list or len(values)>MAX_ROWS or any(type(v) is not int or not 0<=v<2**63 for v in values):
        raise ValueError("bounded nonnegative int64 row IDs required")
    return values


def load_plan(raw,pin):
    if not 0<len(raw)<=MAX_PLAN or sha(raw)!=pin:
        raise ValueError("approved plan digest or size mismatch")
    p=json.loads(raw.decode("utf-8"),object_pairs_hook=unique,parse_constant=bad_constant)
    if type(p) is not dict or set(p)!={"source_sha256","id_column","clauses","expected_ids"}:
        raise ValueError("explicit plan required")
    if type(p["source_sha256"]) is not str or not re.fullmatch(r"[0-9a-f]{64}",p["source_sha256"]) or not field_name(p["id_column"]):
        raise ValueError("source digest and ID column required")
    expected=ids(p["expected_ids"])
    if len(set(expected))!=len(expected):raise ValueError("duplicate approved IDs")
    clauses=p["clauses"]
    if type(clauses) is not list or not 1<=len(clauses)<=32:raise ValueError("bounded conjunction required")
    out=[]
    for c in clauses:
        if type(c) is not dict or set(c)!={"field","op","value"}:raise ValueError("clause shape")
        field,op,v=c["field"],c["op"],c["value"]
        if type(field) is list:
            if not 2<=len(field)<=8 or not all(field_name(k) for k in field):raise ValueError("explicit tuple path")
            field=tuple(field)
        elif not field_name(field):raise ValueError("literal field name")
        if op=="in":
            if type(v) is not list or not 1<=len(v)<=256 or not all(literal(x) and type(x) is type(v[0]) for x in v):
                raise ValueError("bounded homogeneous membership values required")
        elif op not in ("==","!=",">") or not literal(v):
            raise ValueError("unsupported comparison")
        out.append((field,op,v))
    return p,out


def compare_ids(expected,observed):
    e,o=ids(expected),ids(observed)
    return {"matched":e==o,"expected_count":len(e),"observed_count":len(o),
            "missing_ids":sorted(set(e)-set(o)),"extra_ids":sorted(set(o)-set(e)),
            "duplicate_observed_count":len(o)-len(set(o)),
            "order_matches":e==o}


def check(source,approved,pin):
    import pyarrow as pa
    import pyarrow.parquet as pq
    plan,clauses=load_plan(approved,pin)
    if not 0<len(source)<=MAX_SOURCE or sha(source)!=plan["source_sha256"]:
        raise ValueError("approved Parquet source mismatch or size")
    try:meta=pq.ParquetFile(pa.BufferReader(source))
    except pa.ArrowException as exc:raise ValueError("Parquet metadata unavailable") from exc
    if not 0<=meta.metadata.num_rows<=MAX_ROWS:raise ValueError("source row budget")
    # Require an unambiguous top-level ID and use a nested predicate list.
    schema=meta.schema_arrow
    if schema.names.count(plan["id_column"])!=1 or not pa.types.is_int64(schema.field(plan["id_column"]).type):
        raise ValueError("explicit, unambiguous int64 ID column required")
    for field,_,_ in clauses:
        names=(field,) if type(field) is str else field
        current=schema
        for i,name in enumerate(names):
            if not (isinstance(current,pa.Schema) or pa.types.is_struct(current)):
                raise ValueError("non-struct path")
            if current.names.count(name)!=1:
                raise ValueError("missing or ambiguous field")
            current=current.field(name).type
    try:selected=pq.read_table(pa.BufferReader(source),columns=[plan["id_column"]],filters=[clauses])
    except pa.ArrowException as exc:raise ValueError("Parquet filter evidence unavailable") from exc
    return {**compare_ids(plan["expected_ids"],selected.column(0).to_pylist()),
            "source_sha256":plan["source_sha256"],"plan_sha256":pin,"pyarrow":pa.__version__}


def read(path,limit):
    with path.open("rb") as f:return f.read(limit+1)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("source",type=Path);p.add_argument("approved",type=Path)
    p.add_argument("--require-approved-sha256",required=True);a=p.parse_args()
    try:r=check(read(a.source,MAX_SOURCE),read(a.approved,MAX_PLAN),a.require_approved_sha256)
    except (OSError,ValueError,TypeError,KeyError,ImportError,OverflowError,UnicodeError,RecursionError):
        p.exit(2,"nested Parquet filter evidence unavailable\n")
    print(json.dumps(r,sort_keys=True));return int(not r["matched"])


if __name__=="__main__":
    raise SystemExit(main())
