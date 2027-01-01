"""Read-only fixed-width byte-record verification on ordinary local Parquet files."""
import argparse
import hashlib
import json
from pathlib import Path
from fixed_byte_roster import review,unique

MAX_BYTES=64*1024*1024


def inspect(plan,path):
    import pyarrow as pa
    import pyarrow.parquet as pq
    path=Path(path)
    if path.is_symlink() or not path.is_file() or path.stat().st_size>MAX_BYTES:
        raise ValueError("bounded ordinary local file")
    # Validate the independent source shape before decoding output.
    review(plan,{})
    if plan["width"]*len(plan["records"])>MAX_BYTES:
        raise ValueError("declared record volume exceeds budget")
    source=pq.ParquetFile(path)
    schema=source.schema_arrow
    if (schema.names!=["row_id","binary_record"] or not pa.types.is_string(schema.field("row_id").type)
        or source.metadata.num_rows>100000):
        raise ValueError("expected explicit row id and binary record columns")
    dtype=schema.field("binary_record").type
    if not (pa.types.is_binary(dtype) or pa.types.is_large_binary(dtype) or pa.types.is_fixed_size_binary(dtype)):
        raise ValueError("nonbinary record evidence")
    width_matches=pa.types.is_fixed_size_binary(dtype) and dtype.byte_width==plan["width"]
    if source.metadata.num_rows*plan["width"]>MAX_BYTES:
        raise ValueError("row budget")
    table=source.read(columns=["row_id","binary_record"])
    rows={}
    total=0
    for key,value in zip(table["row_id"].to_pylist(),table["binary_record"].to_pylist()):
        if not isinstance(key,str) or not key or key in rows:
            raise ValueError("ambiguous row identity")
        if value is None: rows[key]=None;continue
        if not isinstance(value,bytes):raise ValueError("unexpected record")
        total+=len(value)
        if total>MAX_BYTES:raise ValueError("physical record budget")
        rows[key]=value.hex()
    result=review(plan,rows)
    result["width_matches"]=bool(width_matches)
    result["matched"]=result["matched"] and result["width_matches"]
    return result


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("plan",type=Path)
    p.add_argument("parquet",type=Path)
    p.add_argument("--plan-sha256",required=True)
    a=p.parse_args()
    try:
        raw=a.plan.read_bytes()
        if len(raw)>MAX_BYTES or hashlib.sha256(raw).hexdigest()!=a.plan_sha256:
            raise ValueError("approved plan digest")
        result=inspect(json.loads(raw,object_pairs_hook=unique),a.parquet)
    except (ValueError,KeyError,TypeError,OSError,ImportError):
        p.exit(2,"invalid or unavailable fixed-width Parquet evidence\n")
    print(json.dumps(result,sort_keys=True))
    return int(not result["matched"])


if __name__=="__main__":
    raise SystemExit(main())
