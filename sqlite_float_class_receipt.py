"""Compare intended literal row IDs and numeric storage classes in a trusted SQLite table."""
import argparse
from contextlib import closing
import json
import math
from pathlib import Path
import re
import sqlite3

MAX_FILE=64*1024*1024
MAX_ROWS=10000
CLASSES={"null","nan","positive_infinity","negative_infinity","positive_zero_real",
         "negative_zero_real","finite_real","integer"}


def classify(storage,value):
    if storage=="null" and value is None:return "null"
    if storage=="integer" and type(value) is int:return "integer"
    if storage=="real" and isinstance(value,float):
        if math.isnan(value):return "nan"
        if math.isinf(value):return "positive_infinity" if value>0 else "negative_infinity"
        if value==0:return "negative_zero_real" if math.copysign(1,value)<0 else "positive_zero_real"
        return "finite_real"
    if storage in ("text","blob"):return storage
    raise ValueError("unexpected storage representation")


def validate(plan):
    if not isinstance(plan,dict) or not 1<=len(plan)<=MAX_ROWS:
        raise ValueError("explicit bounded expected ID/class map required")
    for key,value in plan.items():
        if (not isinstance(key,str) or not key or len(key)>256 or not key.isprintable()
                or not isinstance(value,str) or value not in CLASSES):
            raise ValueError("invalid literal key or numeric class")


def read_plan(path):
    with Path(path).open("rb") as stream:
        raw=stream.read(2*1024*1024+1)
    if len(raw)>2*1024*1024:raise ValueError("plan exceeds budget")
    def unique(pairs):
        result={}
        for k,v in pairs:
            if k in result:raise ValueError("duplicate plan key")
            result[k]=v
        return result
    plan=json.loads(raw.decode("utf-8"),object_pairs_hook=unique)
    validate(plan)
    return plan


def compare(path,plan,table,key,column):
    validate(plan)
    path=Path(path).resolve()
    if not path.is_file() or path.stat().st_size>MAX_FILE:
        raise ValueError("expected bounded local SQLite database")
    for name in (table,key,column):
        if not isinstance(name,str) or not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]{0,127}",name):
            raise ValueError("unsupported explicit identifier")
    if key==column:raise ValueError("key and value columns must differ")
    observed={}
    with closing(sqlite3.connect(path.as_uri()+"?mode=ro",uri=True,timeout=5)) as db:
        db.execute("PRAGMA query_only=ON")
        db.execute("BEGIN")
        # Exclude views and virtual tables; only the named ordinary main table.
        tables=[r for r in db.execute("PRAGMA main.table_list") if r[1]==table]
        if len(tables)!=1 or tables[0][2]!="table":
            raise ValueError("ordinary main table required")
        cols={r[1] for r in db.execute(f'PRAGMA main.table_info("{table}")')}
        if not {key,column}<=cols:raise ValueError("explicit columns unavailable")
        sql=f'SELECT "{key}", typeof("{key}"), typeof("{column}"), "{column}" FROM main."{table}" LIMIT {MAX_ROWS+1}'
        for k,key_type,storage,value in db.execute(sql):
            if (len(observed)>=MAX_ROWS or key_type!="text" or not isinstance(k,str)
                    or not k or len(k)>256 or not k.isprintable() or k in observed):
                raise ValueError("invalid, ambiguous or oversized key roster")
            observed[k]=classify(storage,value)
        db.rollback()
    changes=[{"id":k,"expected":plan[k],"observed":observed[k]}
             for k in sorted(plan.keys()&observed.keys()) if plan[k]!=observed[k]]
    missing=sorted(plan.keys()-observed.keys());extra=sorted(observed.keys()-plan.keys())
    return {"scope":"explicit_sqlite_numeric_storage_class_by_literal_id",
            "matches":not (changes or missing or extra),"expected_rows":len(plan),
            "observed_rows":len(observed),"missing":missing,"unexpected":extra,"changes":changes}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("database",type=Path);p.add_argument("plan",type=Path)
    p.add_argument("--table",required=True);p.add_argument("--key",required=True)
    p.add_argument("--column",required=True);a=p.parse_args()
    try:r=compare(a.database,read_plan(a.plan),a.table,a.key,a.column)
    except (OSError,ValueError,TypeError,sqlite3.Error,RecursionError):
        p.exit(2,"numeric storage-class review unavailable\n")
    print(json.dumps(r,sort_keys=True))
    return int(not r["matches"])


if __name__=="__main__":raise SystemExit(main())
