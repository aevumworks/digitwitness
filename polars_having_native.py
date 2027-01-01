"""Actual SQL group-key filter placement over invented Parquet row groups."""
import argparse,json,os,subprocess,sys,tempfile
from pathlib import Path
import polars as pl
from parquet_pruning_receipt import count_read

N=1000
GROUPS=5
def data(layout):
    if layout=="sorted":keys=[k for k in range(GROUPS) for _ in range(N)]
    elif layout=="mixed":keys=[i%GROUPS for i in range(GROUPS*N)]
    else:keys=[None if k==0 else k for k in range(GROUPS) for _ in range(N)]
    return keys,list(range(GROUPS*N))

def query(file,cutoff,style):
    frame=pl.scan_parquet(file)
    clause=f"GROUP BY key HAVING key >= {cutoff}" if style=="having" else f"WHERE key >= {cutoff} GROUP BY key"
    q=pl.SQLContext(t=frame).execute("SELECT key, COUNT(*) AS n, SUM(v) AS s FROM t "+clause,eager=False)
    try:return {"status":"returned","rows":sorted(q.collect().rows())}
    except Exception as exc:return {"status":"error","error":type(exc).__name__}
def replay():
    rows=[]
    with tempfile.TemporaryDirectory() as td:
        for layout in ("sorted","mixed","nullable"):
            keys,values=data(layout)
            file=Path(td)/(layout+".parquet")
            pl.DataFrame({"key":keys,"v":values}).write_parquet(file,row_group_size=N,statistics=True)
            for cutoff in (0,2,4,5):
                expected={}
                for key,v in zip(keys,values):
                    if key is not None and key>=cutoff:
                        n,s=expected.get(key,(0,0));expected[key]=(n+1,s+v)
                expected_rows=[[k,n,s] for k,(n,s) in sorted(expected.items())]
                for style in ("having","where"):
                    env=dict(os.environ,POLARS_VERBOSE="1")
                    r=subprocess.run([sys.executable,"-B",__file__,"--query",str(file),"--cutoff",str(cutoff),"--style",style],env=env,
                                     capture_output=True,text=True,timeout=30,check=True)
                    actual=json.loads(r.stdout)
                    if actual["status"]=="returned":assert actual["rows"]==expected_rows,(layout,cutoff,style,actual,expected_rows)
                    counts=count_read(r.stderr,GROUPS)
                    rows.append({"layout":layout,"cutoff":cutoff,"style":style,"matches":actual["status"]=="returned",
                                 "result":actual,"pruning":counts})
    return rows
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--query");p.add_argument("--cutoff",type=int);p.add_argument("--style",choices=["having","where"]);a=p.parse_args()
    print(json.dumps(query(a.query,a.cutoff,a.style) if a.query else replay(),sort_keys=True,indent=2))
