"""Compile explicit simultaneous stages into never-rebound Polars columns."""
import argparse
import hashlib
import json
from pathlib import Path
import sys

from snapshot_stage_receipt import evaluate, receipt

LIMIT=4*1024*1024

def compile_query(rows, stages):
    # Admission and overflow check against the existing independent oracle.
    evaluate(rows, stages)
    import polars as pl
    serial=0
    def allocate():
        nonlocal serial
        serial+=1
        return f"__snapshot_version_{serial}"
    current={name:allocate() for name in rows[0]}
    # Physical names are independent of every user-visible name, even if
    # those names look like generated names or expression selectors.
    source={physical:[row[name] for row in rows] for name,physical in current.items()}
    query=pl.LazyFrame(source,schema={physical:pl.Int64 for physical in source})
    for stage in stages:
        next_names=dict(current)
        exprs=[]
        for name,expression in stage.items():
            op=expression[0]
            if op=="literal":
                expr=pl.lit(expression[1],dtype=pl.Int64)
            elif op=="column":
                expr=pl.col(current[expression[1]])
            elif op=="offset":
                expr=pl.col(current[expression[1]])+pl.lit(expression[2],dtype=pl.Int64)
            else:
                expr=pl.col(current[expression[1]])+pl.col(current[expression[2]])
            physical=allocate()
            exprs.append(expr.alias(physical))
            next_names[name]=physical
        query=query.with_columns(*exprs)
        current=next_names
    return query.select([pl.col(physical).alias(name) for name,physical in current.items()])

def collect_verified(rows,stages,engine="auto"):
    actual=compile_query(rows,stages).collect(engine=engine).to_dicts()
    report=receipt(rows,stages,actual)
    if not report["matched"]:
        raise ValueError("native output failed independent snapshot receipt")
    return actual

def unique(pairs):
    result={}
    for key,value in pairs:
        if key in result:
            raise ValueError("duplicate JSON key")
        result[key]=value
    return result

def read_plan(path, expected):
    with path.open("rb") as stream:
        raw=stream.read(LIMIT+1)
    if len(raw)>LIMIT or hashlib.sha256(raw).hexdigest()!=expected:
        raise ValueError("size or approved digest")
    plan=json.loads(raw,object_pairs_hook=unique)
    if type(plan) is not dict or set(plan)!={"rows","stages"}:
        raise ValueError("plan shape")
    return plan

def main(args=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("plan",type=Path)
    parser.add_argument("output",type=Path)
    parser.add_argument("--plan-sha256",required=True)
    parser.add_argument("--engine",choices=("auto","streaming"),default="auto")
    a=parser.parse_args(args)
    try:
        plan=read_plan(a.plan,a.plan_sha256)
        output=collect_verified(plan["rows"],plan["stages"],a.engine)
        raw=(json.dumps(output,ensure_ascii=True,separators=(",",":"))+"\n").encode()
        if len(raw)>LIMIT:
            raise ValueError("output byte budget")
        with a.output.open("xb") as stream:
            stream.write(raw)
        if a.output.read_bytes()!=raw:
            raise ValueError("output readback")
        print(json.dumps({"rows":len(output),"sha256":hashlib.sha256(raw).hexdigest()}))
        return 0
    except Exception as exc:
        print(f"Snapshot delivery unavailable: {type(exc).__name__}: {exc}",file=sys.stderr)
        return 2

if __name__=="__main__":
    sys.exit(main())
