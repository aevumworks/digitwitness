"""Native Polars producer, independent PyArrow Parquet reader; invented data only."""
import hashlib,json,tempfile,subprocess,sys
from pathlib import Path
import polars as pl
import pyarrow
from ordered_table_parquet import capture
from ordered_table_receipt import review


def run():
    rows=[]
    with tempfile.TemporaryDirectory() as d:
        p=Path(d)/'table.parquet'
        for keys in (['x','y','x','z'],['z','x','y','x'],['y','z','x','y']):
            values=[3,5,7,11];seen=list(dict.fromkeys(keys));expected=[[k,sum(v for x,v in zip(keys,values) if x==k)] for k in seen]
            data=pl.DataFrame({'a':keys,'b':values})
            for method in ('select','with_columns','agg'):
                for flag in (False,True):
                    base=data.group_by('a',maintain_order=True)
                    if method=='agg':out=base.agg(pl.col('b').sum(),maintain_order=flag)
                    else:
                        base=base.agg(pl.col('b').sum())
                        out=base.select(['a','b'],maintain_order=flag) if method=='select' else base.with_columns(maintain_order=flag)
                    out.write_parquet(p);actual,_=capture(p)
                    for intended in (False,True):
                        cols=[{'name':'a','kind':'string'},{'name':'b','kind':'int64'}]
                        want=[r.copy() for r in expected]
                        if intended:
                            cols.append({'name':'maintain_order','kind':'bool'});want=[r+[flag] for r in want]
                        report=review({'key':'a','columns':cols,'rows':want},actual)
                        assert report['matched']==intended and report['row_order_matches'] and report['shared_compatible_values_match'],report
                        rows.append(dict(method=method,intended=intended,flag=flag,keys=keys,report=report))
            cols=[{'name':'a','kind':'string'},{'name':'b','kind':'int64'}]
            data.group_by('a',maintain_order=True).agg(pl.col('b').sum()).reverse().write_parquet(p);actual,_=capture(p)
            r=review({'key':'a','columns':cols,'rows':expected},actual);assert r['schema_matches'] and r['row_membership_matches'] and r['shared_compatible_values_match'] and not r['row_order_matches']
            rows.append({'method':'reverse-control','keys':keys,'report':r})
        approved=Path(d)/'approved.json';approved.write_text(json.dumps({'key':'a','columns':cols,'rows':expected}),encoding='utf8')
        pin=hashlib.sha256(approved.read_bytes()).hexdigest();exits=[]
        for mode,h,code in (('reversed',pin,1),('correct',pin,0),('correct','0'*64,2)):
            if mode=='correct':data.group_by('a',maintain_order=True).agg(pl.col('b').sum()).write_parquet(p)
            before=(approved.read_bytes(),p.read_bytes())
            r=subprocess.run([sys.executable,'-B','ordered_table_parquet.py',str(approved),str(p),'--plan-sha256',h],capture_output=True)
            assert r.returncode==code,(r.returncode,r.stderr);assert before==(approved.read_bytes(),p.read_bytes());exits.append(r.returncode)
    return {'cli_exits':exits,'polars':pl.__version__,'pyarrow':pyarrow.__version__,'cases':len(rows),'schema_failures':sum(not r['report']['schema_matches'] for r in rows),'order_failures':sum(not r['report']['row_order_matches'] for r in rows),'matched':sum(r['report']['matched'] for r in rows),'rows_sha256':hashlib.sha256(json.dumps(rows,sort_keys=True,separators=(',',':')).encode()).hexdigest()}
if __name__=='__main__':print(json.dumps(run(),sort_keys=True,indent=2))
