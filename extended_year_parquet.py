"""Read-only exact fixed-offset UTC-microsecond Parquet handoff receipt."""
import argparse
import hashlib
import json
from pathlib import Path

from extended_year_index import utc_microseconds

PLAN_LIMIT=8*1024*1024
FILE_LIMIT=64*1024*1024
MAX_ROWS=1000000
MAX_UNCOMPRESSED=128*1024*1024


def unique(pairs):
    out={}
    for k,v in pairs:
        if k in out:
            raise ValueError("duplicate plan key")
        out[k]=v
    return out


def zone_name(offset):
    if type(offset)is not int or not -1439<=offset<=1439:
        raise ValueError("explicit bounded offset minutes")
    if offset==0:
        return "UTC"
    return ("+" if offset>0 else "-")+f"{abs(offset)//60:02d}:{abs(offset)%60:02d}"


def contract(plan):
    if type(plan)is not dict or set(plan)!={"offset_minutes","rows"}:
        raise ValueError("explicit offset and ordered source roster required")
    offset=plan["offset_minutes"];zone=zone_name(offset)
    rows=plan["rows"]
    if type(rows)is not list or not 1<=len(rows)<=MAX_ROWS:
        raise ValueError("bounded nonempty row roster required")
    ids=[];ticks=[];seen=set()
    for row in rows:
        if type(row)is not dict or set(row)!={"id","fields"}:
            raise ValueError("explicit id and civil fields")
        key=row["id"]
        if type(key)is not str or not key or len(key)>256 or key in seen:
            raise ValueError("unique nonempty bounded string IDs")
        seen.add(key);ids.append(key)
        ticks.append(utc_microseconds(row["fields"],offset))
    return zone,ids,ticks


def review(plan,path):
    import pyarrow as pa
    import pyarrow.parquet as pq
    zone,ids,ticks=contract(plan)
    if path.stat().st_size>FILE_LIMIT:
        raise ValueError("file byte budget")
    parquet=pq.ParquetFile(path)
    if (parquet.metadata.num_rows>MAX_ROWS or
            parquet.metadata.num_row_groups>MAX_ROWS or
            sum(parquet.metadata.row_group(i).total_byte_size
                for i in range(parquet.metadata.num_row_groups))>MAX_UNCOMPRESSED):
        raise ValueError("declared Parquet budget")
    schema=parquet.schema_arrow
    findings=[]
    if schema.names.count("id")!=1 or schema.names.count("when")!=1:
        findings.append("required_columns")
    else:
        idtype=schema.field("id").type;typ=schema.field("when").type
        if not (pa.types.is_string(idtype) or pa.types.is_large_string(idtype)):
            findings.append("id_type")
        if not pa.types.is_timestamp(typ) or typ.unit!="us":
            findings.append("microsecond_timestamp_type")
        elif typ.tz!=zone:
            findings.append("fixed_offset_declaration")
    if parquet.metadata.num_rows!=len(ids):
        findings.append("row_count")
    if findings:
        return {"match":False,"findings":findings,"expected_rows":len(ids),
                "observed_rows":parquet.metadata.num_rows,"id_mismatches":None,"tick_mismatches":None}
    table=parquet.read(columns=["id","when"])
    got_ids=table["id"].to_pylist()
    # Do not convert Arrow timestamps to Python datetime, which cannot represent
    # the extended calendar range. Read the actual physical UTC integer ticks.
    got_ticks=table["when"].cast(pa.int64()).to_pylist()
    if len(got_ids)!=len(ids) or len(got_ticks)!=len(ticks):
        raise ValueError("decoded row count differs")
    ni=sum(a!=b for a,b in zip(ids,got_ids))
    nt=sum(a!=b for a,b in zip(ticks,got_ticks))
    if ni:findings.append("ordered_id")
    if nt:findings.append("utc_microseconds")
    return {"match":not findings,"findings":findings,"expected_rows":len(ids),
            "observed_rows":len(got_ids),"id_mismatches":ni,"tick_mismatches":nt}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("approved",type=Path)
    p.add_argument("delivered",type=Path)
    p.add_argument("--approved-sha256",required=True)
    args=p.parse_args()
    try:
        with args.approved.open("rb") as stream:
            raw=stream.read(PLAN_LIMIT+1)
        if len(raw)>PLAN_LIMIT or hashlib.sha256(raw).hexdigest()!=args.approved_sha256:
            raise ValueError("approved pin or byte budget")
        result=review(json.loads(raw,object_pairs_hook=unique),args.delivered)
    except (ValueError,TypeError,OverflowError,OSError,ImportError,RuntimeError,RecursionError):
        p.exit(2,"Parquet handoff evidence unavailable\n")
    print(json.dumps(result,sort_keys=True))
    return int(not result["match"])


if __name__=="__main__":
    raise SystemExit(main())
