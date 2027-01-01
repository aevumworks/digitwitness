"""Independent read-only adapter for ordinary one-column Float64 list Parquet."""
import argparse
import hashlib
import json
from pathlib import Path
from ragged_float_receipt import read,review


def capture(path):
    import pyarrow as pa
    import pyarrow.parquet as pq
    with Path(path).open('rb') as f:raw=f.read(32*1024*1024+1)
    if len(raw)>32*1024*1024:raise ValueError('Parquet byte budget')
    file=pq.ParquetFile(pa.BufferReader(raw));meta=file.metadata
    if len(file.schema_arrow)!=1 or meta.num_rows>100_000 or sum(meta.row_group(i).total_byte_size for i in range(meta.num_row_groups))>64*1024*1024:
        raise ValueError('expected bounded one-column Parquet')
    field=file.schema_arrow.field(0);kind=field.type
    if field.name!='values' or not (pa.types.is_list(kind) or pa.types.is_large_list(kind)) or not pa.types.is_float64(kind.value_type):
        raise ValueError('expected values: list<Float64>')
    return file.read().column(0).to_pylist(),hashlib.sha256(raw).hexdigest()


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('approved');p.add_argument('parquet');p.add_argument('--approved-sha256',required=True);a=p.parse_args()
    try:
        expected=read(a.approved,a.approved_sha256);actual,sha=capture(a.parquet);r=review(expected,actual);r['parquet_sha256']=sha
    except (ValueError,TypeError,OSError,ImportError):p.exit(2,'list evidence unavailable\n')
    print(json.dumps(r,sort_keys=True));return int(not r['ok'])
if __name__=='__main__':raise SystemExit(main())
