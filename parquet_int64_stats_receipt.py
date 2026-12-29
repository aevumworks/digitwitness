"""Check stored Parquet INT64/UINT64 pruning bounds against independently decoded rows."""
import argparse
import hashlib
import json
from pathlib import Path
import re

MAX_BYTES=32*1024*1024
MAX_ROWS=1000000
MAX_GROUPS=256


def review(raw, column, pin):
    import pyarrow as pa
    import pyarrow.compute as pc
    import pyarrow.parquet as pq
    if not 0<len(raw)<=MAX_BYTES or not re.fullmatch(r"[0-9a-f]{64}",pin) or hashlib.sha256(raw).hexdigest()!=pin:
        raise ValueError("unpinned or unbounded snapshot")
    parquet=pq.ParquetFile(pa.BufferReader(raw))
    schema=parquet.schema_arrow
    # Only a direct unique, physical ordinary INT64/UINT64 column;
    # nested, dictionary and logical conversions are outside scope.
    if len(set(schema.names))!=len(schema.names) or column not in schema.names:
        raise ValueError("ambiguous or missing column")
    index=schema.get_field_index(column)
    dtype=schema.field(index).type
    if not (pa.types.is_int64(dtype) or pa.types.is_uint64(dtype)) or len(parquet.schema)!=len(schema) or parquet.schema.column(index).physical_type!="INT64" or parquet.schema.column(index).path!=column:
        raise ValueError("unsupported selected column")
    if not 1<=parquet.num_row_groups<=MAX_GROUPS or parquet.metadata.num_rows>MAX_ROWS:
        raise ValueError("row/group budget")
    reports=[]
    declared_rows=[parquet.metadata.row_group(i).num_rows for i in range(parquet.num_row_groups)]
    if sum(declared_rows)!=parquet.metadata.num_rows or any(n<0 for n in declared_rows):
        raise ValueError("inconsistent row count roster")
    for i in range(parquet.num_row_groups):
        meta=parquet.metadata.row_group(i)
        if meta.num_rows<0 or meta.num_rows>MAX_ROWS:
            raise ValueError("row budget")
        values=parquet.read_row_group(i,columns=[column],use_threads=False)[column]
        if len(values)!=meta.num_rows or values.type!=dtype:
            raise ValueError("decoded row shape mismatch")
        nonnull=len(values)-values.null_count
        stats=meta.column(index).statistics
        null_ok=None
        bounds="not_applicable" if nonnull==0 else "unavailable"
        if stats is not None:
            if stats.has_null_count:
                null_ok=stats.null_count==values.null_count
            if stats.has_min_max:
                if nonnull==0:
                    bounds="mismatch"
                else:
                    actual=pc.min_max(values).as_py()
                    lo,hi=stats.min,stats.max
                    if type(lo)!=int or type(hi)!=int:
                        raise ValueError("noninteger statistics")
                    bounds="covered" if lo<=actual["min"]<=actual["max"]<=hi else "mismatch"
        reports.append({"row_group":i,"rows":len(values),"nonnull_rows":nonnull,
                        "bounds":bounds,"null_count_matched":null_ok})
    mismatch=any(r["bounds"]=="mismatch" or r["null_count_matched"] is False for r in reports)
    unavailable=any(r["bounds"]=="unavailable" or r["null_count_matched"] is None for r in reports)
    return {"matched":not mismatch and not unavailable,"has_mismatch":mismatch,
            "unavailable":unavailable,"sha256":pin,"column":column,
            "scope":("unsigned_int64" if pa.types.is_uint64(dtype) else "signed_int64")+"_rowgroup_pruning_bounds_and_declared_null_count","row_groups":reports}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("parquet",type=Path)
    p.add_argument("--column",required=True)
    p.add_argument("--require-sha256",required=True)
    a=p.parse_args()
    try:
        with a.parquet.open("rb") as f:raw=f.read(MAX_BYTES+1)
        result=review(raw,a.column,a.require_sha256)
    except (OSError,ValueError,TypeError,ImportError,RuntimeError,OverflowError):
        p.exit(2,"selected Parquet statistics evidence unavailable\n")
    print(json.dumps(result,sort_keys=True))
    return 1 if result["has_mismatch"] else 2 if result["unavailable"] else 0


if __name__=="__main__":
    raise SystemExit(main())
