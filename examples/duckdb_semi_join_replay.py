"""Real DuckDB right-only semijoin with downstream one-to-one left join."""
import itertools,json
import duckdb
from semi_join_receipt import expected,review

CASES={
 "cross":("(t b cross join t c)","true",lambda rows:[True]*(len(rows)**2)),
 "greater":("t b","b.i > b.j",lambda rows:[None if j is None else i>j for i,j in rows]),
 "null":("t b","b.j is null",lambda rows:[j is None for i,j in rows]),
 "false":("t b","b.i < 0",lambda rows:[i<0 for i,j in rows]),
}
TABLES=[[(1,1),(2,1)],[(1,2),(2,2)],[(1,None),(2,0),(3,3)],[(1,None),(2,None)],[(1,0)],[]]
def replay():
    counts={};examples=[]
    for rows,(case,(right,cond,truth)),mode in itertools.product(TABLES,CASES.items(),("default","no_stats","no_join_order","exists")):
        p={"left_ids":[str(i) for i,j in rows],"right_truth":truth(rows)}
        wanted=expected(p)
        # All i are unique and nonnull, so the downstream left join and
        # null-safe identity filter preserve the independently known roster.
        if mode=="exists":
            sql=f"select a.i from t a left join t d on d.i=a.i where d.i is not distinct from a.i and exists(select 1 from {right} where {cond}) order by all"
        else:
            sql=f"select a.i from t a semi join {right} on {cond} left join t d on d.i=a.i where d.i is not distinct from a.i order by all"
        with duckdb.connect(":memory:",config={"threads":1}) as c:
            c.execute("create table t(i integer,j integer)")
            if rows:c.executemany("insert into t values (?,?)",rows)
            if mode in ("no_stats","no_join_order"):
                c.execute("set disabled_optimizers = '"+("statistics_propagation" if mode=="no_stats" else "join_order")+"'")
            got=[str(i) for i, in c.execute(sql).fetchall()]
        r=review(p,got)
        group=counts.setdefault(mode,{"checked":0,"different":0,"extra_occurrences":0,"missing_occurrences":0})
        group["checked"]+=1;group["different"]+=not r["matched"]
        group["extra_occurrences"]+=r["extra_occurrences"];group["missing_occurrences"]+=r["missing_occurrences"]
        if not r["matched"] and len(examples)<8:examples.append({"table":rows,"case":case,"mode":mode,"expected":wanted,"actual":got})
    return {"duckdb":duckdb.__version__,"counts":counts,"examples":examples}
if __name__=="__main__":print(json.dumps(replay(),sort_keys=True,indent=2))
