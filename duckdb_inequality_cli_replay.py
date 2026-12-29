"""Capture actual partitions, including a complete but semantically wrong pair."""
import hashlib,json,subprocess,tempfile,sys
from pathlib import Path
from collections import Counter
import duckdb
from semi_partition_receipt import review as coverage

def replay():
    db=duckdb.connect(':memory:');db.execute('SET threads=1');counts=Counter();example={}
    left=[{'id':f'r{i}','value':v} for i,v in enumerate((None,-2**63,0,0,2**63-1))]
    db.execute('CREATE TABLE l(id VARCHAR,v BIGINT)');db.executemany('INSERT INTO l VALUES (?,?)',[(r['id'],r['value']) for r in left]);db.execute('CREATE TABLE r(v BIGINT)')
    def ids(s):return [x[0] for x in db.execute(s).fetchall()]
    dump=lambda x:json.dumps(x,sort_keys=True,separators=(',',':')).encode();sha=lambda b:hashlib.sha256(b).hexdigest()
    try:
        with tempfile.TemporaryDirectory() as td:
            p,f=Path(td)/'plan.json',Path(td)/'observed.json'
            def cli(raw,data,pin,want):
                p.write_bytes(raw);f.write_bytes(data)
                run=subprocess.run([sys.executable,'-S','-B',str(Path(__file__).with_name('inequality_partition_receipt.py')),str(p),str(f),'--require-plan-sha256',pin],capture_output=True,text=True)
                assert run.returncode==want and p.read_bytes()==raw and f.read_bytes()==data,(run.returncode,run.stderr)
                if want<2:
                    report=json.loads(run.stdout);assert report['matched']==(want==0) and report['observed_sha256']==sha(data) and report['plan_sha256']==pin
                else:assert not run.stdout
            for right in ([],[None,-1,1]):
                db.execute('DELETE FROM r')
                if right:db.executemany('INSERT INTO r VALUES (?)',[(v,) for v in right])
                for sign in ('<','<=','>','>='):
                    plan={'op':sign,'left':left,'right':right};raw=dump(plan);pin=sha(raw)
                    agg='max' if sign in ('<','<=') else 'min'
                    pred=f'(v {sign} (SELECT {agg}(v) FROM r))';coalesce=f'(coalesce(v,0) {sign} (SELECT {agg}(v) FROM r))'
                    native={k:ids(f'SELECT l.id FROM l {k.upper()} JOIN r ON l.v {sign} r.v ORDER BY l.id') for k in ('semi','anti')}
                    reduced={'semi':ids(f'SELECT id FROM l WHERE {pred} IS TRUE ORDER BY id'),'anti':ids(f'SELECT id FROM l WHERE {pred} IS NOT TRUE ORDER BY id')}
                    naive=dict(reduced,anti=ids(f'SELECT id FROM l WHERE NOT {pred} ORDER BY id'))
                    coerced={'semi':ids(f'SELECT id FROM l WHERE {coalesce} IS TRUE ORDER BY id'),'anti':ids(f'SELECT id FROM l WHERE {coalesce} IS NOT TRUE ORDER BY id')}
                    for mode,out,want in [('native',native,0),('reduced',reduced,0),('naive_not',naive,1),('coalesced',coerced,1 if right else 0)]:
                        data=dump(out|{'plan_sha256':pin});cli(raw,data,pin,want);counts[f'{mode}/exit{want}']+=1
                        if want==1 and coverage({'left_ids':[r['id'] for r in left]},out)['matched']:
                            counts['wrong_but_complete']+=1;example.setdefault('coalesced',{'op':sign,'right':right,'native':native,'observed':out})
            cli(raw,dump(reduced|{'plan_sha256':pin}),'0'*64,2);counts['stale_plan']=1
            cli(raw,dump(reduced|{'plan_sha256':'0'*64}),pin,2);counts['stale_observed']=1
            cli(raw,dump(dict(reduced,plan_sha256=pin,semi=reduced['semi']+reduced['semi'][:1] or ['unknown'])),pin,1);counts['duplicate_or_unknown']=1
            dupe=raw[:-1]+b',"op":"<"}';cli(dupe,dump(reduced|{'plan_sha256':sha(dupe)}),sha(dupe),2);counts['duplicate_plan_key']=1
        return {'duckdb':duckdb.__version__,'native_partition_pairs':32,'cli_decisions':36,'counts':dict(counts),'examples':example}
    finally:db.close()
if __name__=='__main__':print(json.dumps(replay(),sort_keys=True,indent=2))
