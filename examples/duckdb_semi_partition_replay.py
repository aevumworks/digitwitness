"""Conservation of approved left roster across native SEMI and ANTI queries."""
import itertools,json
import duckdb
from semi_partition_receipt import review
from semi_join_receipt import expected
from examples.duckdb_semi_join_replay import CASES,TABLES

def replay():
    groups={};examples=[]
    for rows,(case,(right,cond,truth)),mode in itertools.product(TABLES,CASES.items(),("default","exists")):
        plan={"left_ids":[str(i) for i,j in rows]}
        wanted=set(expected(dict(plan,right_truth=truth(rows))))
        outputs={}
        with duckdb.connect(":memory:",config={"threads":1}) as c:
            c.execute("create table t(i integer,j integer)")
            if rows:c.executemany("insert into t values (?,?)",rows)
            for label in ("semi","anti"):
                if mode=="default":
                    sql=f"select a.i from t a {label} join {right} on {cond} left join t d on d.i=a.i where d.i is not distinct from a.i order by all"
                else:
                    sql=f"select a.i from t a left join t d on d.i=a.i where d.i is not distinct from a.i and {'not ' if label=='anti' else ''}exists(select 1 from {right} where {cond}) order by all"
                outputs[label]=[str(i) for i, in c.execute(sql).fetchall()]
        r=review(plan,outputs)
        g=groups.setdefault(mode,{"pairs":0,"partition_different":0,"semantic_different":0,"extra_occurrences":0,"missing_occurrences":0})
        g["pairs"]+=1;g["partition_different"]+=not r["matched"];g["extra_occurrences"]+=r["extra_occurrences"];g["missing_occurrences"]+=r["missing_occurrences"]
        semantic=outputs["semi"]==sorted(wanted) and outputs["anti"]==sorted(set(plan["left_ids"])-wanted)
        g["semantic_different"]+=not semantic
        if not r["matched"] and len(examples)<6:examples.append({"case":case,"table":rows,"mode":mode,"receipt":r})
    return {"duckdb":duckdb.__version__,"groups":groups,"examples":examples}
if __name__=="__main__":print(json.dumps(replay(),sort_keys=True,indent=2))
