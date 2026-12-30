"""Native Parquet index roundtrips; trusted bounded files only, read-only capture."""
import argparse,json
from pathlib import Path
import tempfile
from parquet_index_receipt import normalized,review


def snapshot(frame):
    import pandas as pd
    idx=frame.index;kind=type(idx).__name__
    if kind=='MultiIndex':keys=[list(v) for v in idx.tolist()]
    else:keys=[[v] for v in idx.tolist()]
    value={'names':list(idx.names),'keys':keys,'columns':list(frame.columns),'index_kind':kind};normalized(value);return value


def capture(path):
    import pyarrow.parquet as pq
    p=Path(path)
    if not p.is_file() or p.stat().st_size>16*1024*1024:raise ValueError('trusted bounded Parquet required')
    f=pq.ParquetFile(p)
    if f.metadata.num_rows>100000 or f.metadata.num_columns>1000:raise ValueError('table budget')
    return snapshot(f.read().to_pandas())


def replay():
    import pandas as pd,pyarrow as pa,pyarrow.parquet as pq
    cases=[]
    specifications=[('range',pd.RangeIndex(10,16,2,name='row'),{'names':['row'],'keys':[[10],[12],[14]],'columns':['value'],'index_kind':'RangeIndex'}),('literal',pd.Index(['A','B','C'],name='row'),{'names':['row'],'keys':[['A'],['B'],['C']],'columns':['value'],'index_kind':'Index'}),('multi',pd.MultiIndex.from_arrays([['N','N','S'],[1,2,1]],names=['region','seq']),{'names':['region','seq'],'keys':[['N',1],['N',2],['S',1]],'columns':['value'],'index_kind':'MultiIndex'})]
    with tempfile.TemporaryDirectory() as td:
        f=Path(td)/'table.parquet'
        for name,idx,approved in specifications:
            frame=pd.DataFrame({'value':[1,2,3]},index=idx)
            for preserve in (None,True,False):
                for store in (True,False):
                    table=pa.Table.from_pandas(frame,preserve_index=preserve);pq.write_table(table,f,store_schema=store);before=f.read_bytes();observed=capture(f)
                    assert pq.read_table(f)['value'].to_pylist()==[1,2,3] and before==f.read_bytes()
                    r=review(approved,observed);assert r['matches']==(preserve is not False and store)
                    cases.append({'case':name,'preserve_index':preserve,'store_schema':store,'observed':observed,'matches':r['matches'],'index_kind_matches':r['index_kind_matches']})
    return {'pandas':pd.__version__,'pyarrow':pa.__version__,'cases':cases,'all_value_columns_match':True,'logical_index_matches':sum(c['matches'] for c in cases)}
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--capture');a=p.parse_args();print(json.dumps(capture(a.capture) if a.capture else replay(),sort_keys=True,indent=2))
