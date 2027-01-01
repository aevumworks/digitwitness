"""Build ordinary invented sensor list fixtures in a new directory."""
import hashlib,json,sys
from pathlib import Path
import polars as pl
import pyarrow.parquet as pq


def sha(x):return hashlib.sha256(x).hexdigest()
def emit(path,obj):path.write_text(json.dumps(obj,ensure_ascii=False,separators=(',',':'))+'\n',encoding='utf8')

def build(root):
    root=Path(root)
    if root.exists() and any(root.iterdir()):raise ValueError('empty output directory required')
    root.mkdir(parents=True,exist_ok=True)
    approved=[[1.0]]
    emit(root/'approved.json',approved)
    cases=[]
    for name,values in [('exact',[[1.]]),('repeated-sample',[[1.,1.]]),('changed-sample',[[2.]]),('null-row',[None]),('empty-row',[[]]),('missing-row',[])]:
        pqfile=root/f'{name}.parquet'
        pl.Series('values',values,dtype=pl.List(pl.Float64)).to_frame().write_parquet(pqfile)
        observed=pq.read_table(pqfile).column(0).to_pylist()
        assert observed==values
        jfile=root/f'{name}.json';emit(jfile,observed)
        cases.append(dict(name=name,json_sha256=sha(jfile.read_bytes()),parquet_sha256=sha(pqfile.read_bytes())))
    emit(root/'manifest.json',dict(approved_sha256=sha((root/'approved.json').read_bytes()),cases=cases,producer=pl.__version__))

if __name__=='__main__':build(sys.argv[1])
