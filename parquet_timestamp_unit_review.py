"""Read selected trusted local Parquet columns and review exact timestamp conversion."""
import argparse
import hashlib
import json
from pathlib import Path
from arrow_snapshot_review import load,fields,read,sha
from timestamp_unit_receipt import analyze,UNITS

LIMIT=32*1024*1024


def capture(path, id_column, tick_column, required_digest=None):
    import pyarrow as pa
    import pyarrow.parquet as pq
    with Path(path).open("rb") as f:raw=f.read(LIMIT+1)
    digest=sha(raw)
    if not 0<len(raw)<=LIMIT or (required_digest is not None and digest!=required_digest):
        raise ValueError("Parquet bound or approved source digest")
    file=pq.ParquetFile(pa.BufferReader(raw))
    meta=file.metadata
    if not 1<=meta.num_rows<=10000 or not 1<=meta.num_row_groups<=256 or not 1<=meta.num_columns<=128:
        raise ValueError("bounded trusted table required")
    if sum(meta.row_group(i).total_byte_size for i in range(meta.num_row_groups))>LIMIT:
        raise ValueError("declared decoded size budget")
    schema=file.schema_arrow
    if len(schema.names)!=len(set(schema.names)) or id_column not in schema.names or tick_column not in schema.names or id_column==tick_column:
        raise ValueError("unique selected column names")
    if not pa.types.is_string(schema.field(id_column).type) or not pa.types.is_timestamp(schema.field(tick_column).type):
        raise ValueError("explicit string IDs and timestamp column required")
    table=file.read(columns=[id_column,tick_column],use_threads=False)
    ids=table[id_column].to_pylist()
    tick=table[tick_column]
    words=tick.cast(pa.int64()).to_pylist()
    result=dict(unit=tick.type.unit,zone=tick.type.tz,rows=[
        dict(id=k,tick=None if v is None else str(v)) for k,v in zip(ids,words)])
    return result,digest


def review(source,received,contract,pin):
    raw=read(contract)
    if sha(raw)!=pin:raise ValueError("approved contract digest")
    p=load(raw)
    fields(p,("source_sha256","id_column","timestamp_column","source_unit","target_unit","zone","policy"))
    if not isinstance(p["source_sha256"],str) or len(p["source_sha256"])!=64:
        raise ValueError("source digest")
    for name in ("id_column","timestamp_column"):
        if not isinstance(p[name],str) or not 1<=len(p[name])<=128:raise ValueError("selected column")
    a,a_digest=capture(source,p["id_column"],p["timestamp_column"],p["source_sha256"])
    if a["unit"]!=p["source_unit"] or a["zone"]!=p["zone"]:
        raise ValueError("approved source declaration does not match")
    b,b_digest=capture(received,p["id_column"],p["timestamp_column"])
    r=analyze(dict(source_unit=p["source_unit"],target_unit=p["target_unit"],
                   zone=p["zone"],policy=p["policy"],rows=a["rows"]),b)
    return dict(**r,source_sha256=a_digest,received_sha256=b_digest,contract_sha256=pin)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("source");p.add_argument("received");p.add_argument("contract")
    p.add_argument("--require-contract-sha256",required=True);a=p.parse_args()
    try:r=review(a.source,a.received,a.contract,a.require_contract_sha256)
    except Exception as e:p.exit(2,"Parquet timestamp review unavailable ("+type(e).__name__+")\n")
    print(json.dumps(r,sort_keys=True));return int(not r["matches"])


if __name__=="__main__":raise SystemExit(main())
