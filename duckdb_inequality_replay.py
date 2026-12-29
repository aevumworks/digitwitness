"""Real DuckDB inequality join and aggregate rewrite with null-aware oracle."""
import json,itertools,operator
from collections import Counter
import duckdb
from inequality_partition_receipt import expected,review

def replay():
    db=duckdb.connect(':memory:');db.execute('SET threads=1');counts=Counter();example={}
    basis=(None,-1,0,1);left=[{'id':f'r{i}','value':v} for i,v in enumerate(basis+(0,-2**63,2**63-1))]
    db.execute('CREATE TABLE l(id VARCHAR, v BIGINT)');db.executemany('INSERT INTO l VALUES (?,?)',[(r['id'],r['value']) for r in left]);db.execute('CREATE TABLE r(v BIGINT)')
    def ids(sql):return [x[0] for x in db.execute(sql).fetchall()]
    ops={'<':operator.lt,'<=':operator.le,'>':operator.gt,'>=':operator.ge}
    try:
        rights=list(itertools.chain.from_iterable(itertools.product(basis,repeat=n) for n in range(4)))+[(None,-2**63,2**63-1),(-2**63,), (2**63-1,)]
        for right in rights:
            db.execute('DELETE FROM r')
            if right:db.executemany('INSERT INTO r VALUES (?)',[(v,) for v in right])
            for sign,op in ops.items():
                plan={'left':left,'right':list(right),'op':sign}
                brute=[p['id'] for p in left if any(p['value'] is not None and v is not None and op(p['value'],v) for v in right)]
                want={'semi':brute,'anti':[p['id'] for p in left if p['id'] not in brute]}
                assert expected(plan)==want
                native={k:ids(f'SELECT l.id FROM l {k.upper()} JOIN r ON l.v {sign} r.v ORDER BY l.id') for k in want}
                agg='max' if sign in ('<','<=') else 'min';pred=f'(l.v {sign} (SELECT {agg}(v) FROM r))'
                reduced={'semi':ids(f'SELECT id FROM l WHERE {pred} IS TRUE ORDER BY id'),'anti':ids(f'SELECT id FROM l WHERE {pred} IS NOT TRUE ORDER BY id')}
                naive=dict(reduced,anti=ids(f'SELECT id FROM l WHERE NOT {pred} ORDER BY id'))
                for mode,obs in [('native',native),('reduced',reduced),('naive_not',naive)]:
                    result=review(plan,obs);state='match' if result['matched'] else 'different';counts[f'{mode}/{state}']+=1
                    if not result['matched']:example.setdefault(mode,{'op':sign,'right':list(right),'expected_anti':want['anti'],'observed_anti':obs['anti']})
        return {'duckdb':duckdb.__version__,'left_rows':len(left),'right_cases':len(rights),'counts':dict(counts),'examples':example}
    finally:db.close()
if __name__=='__main__':print(json.dumps(replay(),sort_keys=True,indent=2))
