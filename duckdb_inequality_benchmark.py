"""Local timing observation, no fixed CI performance threshold."""
import json,time,statistics,platform
import duckdb

def run():
    db=duckdb.connect(':memory:');db.execute('SET threads=1')
    try:
        db.execute('CREATE TABLE l AS SELECT i AS v FROM range(1000000) t(i) UNION ALL SELECT NULL::BIGINT')
        db.execute('CREATE TABLE r AS SELECT i%10000 AS v FROM range(100000) t(i) UNION ALL SELECT NULL::BIGINT')
        q={'native':'SELECT count(*) FROM l ANTI JOIN r ON l.v < r.v','reduced':'SELECT count(*) FROM l WHERE (l.v < (SELECT max(v) FROM r)) IS NOT TRUE'}
        results={k:[] for k in q};plans={}
        for k,s in q.items():
            assert db.execute(s).fetchone()==(990002,)
            plan=json.loads(db.execute('EXPLAIN (FORMAT JSON) '+s).fetchone()[1]);stack=list(plan);names=[]
            while stack:
                node=stack.pop();names.append(node['name'].strip());stack.extend(node['children'])
            plans[k]=names
        for i in range(5):
            for k in (list(q) if i%2==0 else list(q)[::-1]):
                start=time.perf_counter();got=db.execute(q[k]).fetchone();elapsed=time.perf_counter()-start
                assert got==(990002,);results[k].append(round(elapsed,6))
        return {'duckdb':duckdb.__version__,'platform':platform.system()+' '+platform.machine(),'threads':1,'rows_left':1000001,'rows_right':100001,'expected_count':990002,'wall_seconds':results,'median_seconds':{k:statistics.median(v) for k,v in results.items()},'physical_plan_markers':plans}
    finally:db.close()
if __name__=='__main__':print(json.dumps(run(),sort_keys=True,indent=2))
