"""Check a single-scan Polars verbose row-group observation, not a plan guess."""
import re
PUSH=re.compile(r"\[ParquetFileReader\]: Predicate pushdown: reading ([0-9]+) / ([0-9]+) row groups")
DEFER=re.compile(r"\[ParquetFileReader\]: Deferred cached reads: ([0-9]+) / ([0-9]+) row groups")

def count_read(log,total):
    if not isinstance(log,str) or len(log)>4*1024*1024 or type(total)!=int or total<1:
        raise ValueError("bounded single scan evidence required")
    push=[tuple(map(int,m)) for m in PUSH.findall(log)]
    deferred=[tuple(map(int,m)) for m in DEFER.findall(log)]
    if len(push)>1 or len(deferred)>1:return {"status":"unavailable"}
    if push:
        read,n=push[0]
        if n!=total or not 0<=read<=n or deferred and deferred[0]!=(read,read):
            return {"status":"unavailable"}
        return {"status":"observed","read":read,"total":total,"basis":"predicate_pushdown"}
    if deferred:
        read,n=deferred[0]
        if n!=total or not 0<=read<=n:return {"status":"unavailable"}
        return {"status":"observed","read":read,"total":total,"basis":"deferred_cached_reads"}
    return {"status":"unavailable"}

def main():
    import argparse,json
    from pathlib import Path
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("log",type=Path);p.add_argument("--total-row-groups",type=int,required=True);a=p.parse_args()
    try:
        with a.log.open("rb") as f:data=f.read(4*1024*1024+1)
        if len(data)>4*1024*1024:raise ValueError("log budget")
        r=count_read(data.decode("utf-8"),a.total_row_groups)
    except (ValueError,OSError,UnicodeError):
        p.exit(2,"Parquet read evidence unavailable\n")
    print(json.dumps(r,sort_keys=True))
    return 0 if r["status"]=="observed" else 2
if __name__=="__main__":raise SystemExit(main())
