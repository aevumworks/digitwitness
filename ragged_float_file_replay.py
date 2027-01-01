import hashlib,json,subprocess,sys,tempfile
from pathlib import Path
import polars as pl


def verify():
    count=0
    cases=[([[1.]],[[1.,1.]],1),([[1.,1.]],[[1.]],1),([[0.5],None,[]],[[0.5],[],[]],1),([[1.,2.]],[[2.,1.]],1),([[1.]],[[1.]],0),([[],None,[None,1.]],[[],None,[None,1.]],0)]
    with tempfile.TemporaryDirectory() as root:
        p=Path(root)
        for i,(a,b,code) in enumerate(cases):
            approved=p/f'{i}.json';approved.write_text(json.dumps(a));pin=hashlib.sha256(approved.read_bytes()).hexdigest()
            actual=p/f'{i}.parquet';pl.Series('values',b,dtype=pl.List(pl.Float64)).to_frame().write_parquet(actual)
            before=hashlib.sha256(actual.read_bytes()).hexdigest()
            cmd=[sys.executable,'-B','ragged_float_parquet.py',str(approved),str(actual),'--approved-sha256',pin]
            r=subprocess.run(cmd,capture_output=True);assert r.returncode==code,(i,r.stderr,r.stdout);assert json.loads(r.stdout)['parquet_sha256']==before
            assert hashlib.sha256(actual.read_bytes()).hexdigest()==before
            count+=1
            r=subprocess.run(cmd[:-1]+['0'*64],capture_output=True);assert r.returncode==2;count+=1
    print(f'{count} file acceptance checks passed')
if __name__=='__main__':verify()
