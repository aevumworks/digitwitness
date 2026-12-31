"""Optional native read-only adapter for trusted, bounded Parquet scalar tables."""
import argparse,hashlib,json
from pathlib import Path
from scalar_table_search import read
from ordered_table_receipt import review

def capture(path):
    import pyarrow as pa
    import pyarrow.parquet as pq
    with Path(path).open('rb') as f:raw=f.read(32*1024*1024+1)
    if len(raw)>32*1024*1024:raise ValueError('Parquet byte budget')
    file=pq.ParquetFile(pa.BufferReader(raw));meta=file.metadata
    if meta.num_rows>100000 or not 1<=meta.num_columns<=128 or sum(meta.row_group(i).total_byte_size for i in range(meta.num_row_groups))>64*1024*1024:raise ValueError('table budget')
    cols=[]
    for field in file.schema_arrow:
        t=field.type
        kind='string' if pa.types.is_string(t) or pa.types.is_large_string(t) else 'int64' if pa.types.is_int64(t) else 'bool' if pa.types.is_boolean(t) else None
        if kind is None:raise ValueError('unsupported scalar type')
        cols.append({'name':field.name,'kind':kind})
    if len({c['name'] for c in cols})!=len(cols):raise ValueError('duplicate column names')
    actual=file.read();rows=[[row[c['name']] for c in cols] for row in actual.to_pylist()]
    return {'columns':cols,'rows':rows},hashlib.sha256(raw).hexdigest()

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('plan',type=Path);p.add_argument('parquet',type=Path);p.add_argument('--plan-sha256',required=True);a=p.parse_args()
    try:
        raw,plan=read(a.plan)
        if hashlib.sha256(raw).hexdigest()!=a.plan_sha256:raise ValueError('plan pin')
        actual,sha=capture(a.parquet);r=review(plan,actual);r['parquet_sha256']=sha
    except (ValueError,TypeError,OSError,ImportError,RecursionError,OverflowError):p.exit(2,'table evidence unavailable\n')
    print(json.dumps(r,sort_keys=True));return int(not r['matched'])
if __name__=='__main__':raise SystemExit(main())
