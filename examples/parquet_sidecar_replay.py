"""Actual sidecar persistence replay on synthetic homogeneous Parquet files."""
import tempfile,json,itertools,decimal,datetime,collections
from parquet_sidecar_receipt import review,pin
from pathlib import Path
import pyarrow as pa
import pyarrow.parquet as pq
s=pa.schema([
 ('id',pa.int64()),('amount',pa.decimal128(8,2)),('time',pa.timestamp('us')),('parts',pa.list_(pa.field('item',pa.int32()))),('wide',pa.uint32())
],metadata={b'owner':b'synthetic'})
t=pa.Table.from_pylist([{'id':i,'amount':decimal.Decimal(i).quantize(decimal.Decimal('.01')),'time':datetime.datetime(2025,1,1,0,0,i),'parts':[i,i+1],'wide':i+7} for i in range(6)],schema=s)
def fingerprint(m):
    return {'schema':str(m.schema).splitlines()[1:],'kv':m.metadata,'rows':m.num_rows,'groups':[
      {'rows':m.row_group(i).num_rows,'columns':[{'path':m.row_group(i).column(j).path_in_schema,'file':m.row_group(i).column(j).file_path,'physical':m.row_group(i).column(j).physical_type,'n':m.row_group(i).column(j).num_values,'stats':str(m.row_group(i).column(j).statistics).splitlines()[1:]} for j in range(m.num_columns)]} for i in range(m.num_row_groups)]}
def metadata(paths):
    ms=[]
    for p in paths:
       m=pq.read_metadata(p);m.set_file_path(p.name);ms.append(m)
    return ms
rows=[]
for int96,compliant,decimal_int,ver in itertools.product((False,True),(False,True),(False,True),('1.0','2.6')):
    options={'use_deprecated_int96_timestamps':int96,'use_compliant_nested_type':compliant,'store_decimal_as_integer':decimal_int,'version':ver}
    with tempfile.TemporaryDirectory() as d:
      root=Path(d);paths=[root/'a.parquet',root/'b.parquet']
      for i,p in enumerate(paths):pq.write_table(t.slice(i*3,3),p,row_group_size=2,**options)
      ms=metadata(paths); assert ms[0].schema.equals(ms[1].schema)
      expected={'schema':fingerprint(ms[0])['schema'],'kv':ms[0].metadata,'rows':sum(m.num_rows for m in ms),'groups':sum([fingerprint(m)['groups'] for m in ms],[])}
      for route in ('default','same_options','preserve_first'):
        p=root/route
        try:
          ms=metadata(paths)
          if route=='preserve_first':
            acc=ms[0]
            for m in ms[1:]:acc.append_row_groups(m)
            acc.write_metadata_file(p)
          else:pq.write_metadata(ms[0].schema.to_arrow_schema(),p,metadata_collector=ms,**(options if route=='same_options' else {}))
          observed=pq.read_metadata(p)
          sources={q.name:q.read_bytes() for q in paths}
          plan=json.dumps({"files":[{"name":k,"sha256":pin(v)} for k,v in sources.items()]}).encode()
          report=review(plan,pin(plan),sources,p.read_bytes())
          assert report["matched"]==(fingerprint(observed)==expected),(route,options,report)
          state='matched' if fingerprint(observed)==expected else 'different'
        except (ValueError,TypeError,OSError,RuntimeError) as e:state=type(e).__name__
        rows.append({'options':options,'route':route,'state':state})
counts={route:dict(collections.Counter(x["state"] for x in rows if x["route"]==route)) for route in ("default","same_options","preserve_first")}
assert counts=={"default":{"RuntimeError":14,"different":2},"same_options":{"different":14,"matched":2},"preserve_first":{"matched":16}},counts
print(json.dumps({"pyarrow":pa.__version__,"counts":counts,"cases":len(rows)},sort_keys=True))
