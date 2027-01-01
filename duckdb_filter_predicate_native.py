"""Bounded DuckDB table/Parquet filter-position equivalence and actual plan observation."""
import hashlib
import json
from pathlib import Path
import tempfile
import sys
import duckdb
from predicate_filter_receipt import expected,review


def scan_filters(plan):
    out=[]
    def visit(node):
        extra=node.get("extra_info",{})
        if "Filters" in extra:out.append({"operator":node["name"].strip(),"filter":extra["Filters"]})
        for child in node.get("children",[]):visit(child)
    for node in plan:visit(node)
    return out


def run():
    results=[]
    with tempfile.TemporaryDirectory() as d:
        con=duckdb.connect(":memory:")
        con.execute("SET threads=1")
        for nullable in (False,True):
            table="nullable_t" if nullable else "nonnull_t"
            rows=[{"id":i,"x":None if nullable and i%17==0 else i//2048} for i in range(16384)]
            con.execute(f"CREATE TABLE {table}(id INTEGER, x INTEGER"+("" if nullable else " NOT NULL")+")")
            con.execute(f"INSERT INTO {table} SELECT i::INTEGER,"+
                ("CASE WHEN i%17=0 THEN NULL ELSE (i//2048)::INTEGER END" if nullable else "(i//2048)::INTEGER")+" FROM range(16384) r(i)")
            parquet=Path(d)/(table+".parquet")
            con.execute(f"COPY {table} TO ? (FORMAT PARQUET, ROW_GROUP_SIZE 2048)",[str(parquet)])
            for storage in ("table","parquet"):
                source=table if storage=="table" else "read_parquet(?)"
                params=[] if storage=="table" else [str(parquet)]
                for target,excluded in ((1,2),(2,1),(7,2),(-1,2)):
                    for kind in ("coalesce_false_eq","nullif_eq"):
                        plan={"kind":kind,"target":target,"excluded":None if kind=="coalesce_false_eq" else excluded,"rows":rows}
                        want=expected(plan)
                        predicates=[f"COALESCE(x = {target}, FALSE)" if kind=="coalesce_false_eq" else f"NULLIF(x, {excluded}) = {target}",f"x = {target}"]
                        outputs=[]
                        for expr in predicates:
                            sql=f"SELECT id FROM {source} WHERE {expr} ORDER BY id"
                            selected=[r[0] for r in con.execute(sql,params).fetchall()]
                            assert review(plan,{"ids":selected})["matched"]
                            explain=json.loads(con.execute("EXPLAIN (FORMAT JSON) "+sql,params).fetchone()[1])
                            outputs.append({"filter_plan":scan_filters(explain),
                              "roster_sha256":hashlib.sha256(json.dumps(selected,separators=(",",":")).encode()).hexdigest()})
                        assert outputs[0]["roster_sha256"]==outputs[1]["roster_sha256"]
                        results.append({"nullable":nullable,"storage":storage,"kind":kind,"target":target,
                                        "excluded":plan["excluded"],"selected":len(want),"original":outputs[0],"equality":outputs[1]})
        projection=con.execute("SELECT COALESCE(NULL::INTEGER=1,FALSE), NULL::INTEGER=1, NULLIF(2,2)=1, 2=1").fetchone()
        assert projection==(False,None,None,False)
        con.close()
    return {"duckdb":duckdb.__version__,"rows_per_table":16384,"projection_control":list(projection),"cases":results}


def demo():
    con=duckdb.connect(":memory:")
    rows=[{"id":i,"x":x} for i,x in enumerate([None,1,2,1,0,None,2])]
    con.execute("CREATE TABLE t(id INTEGER,x INTEGER)")
    con.executemany("INSERT INTO t VALUES (?,?)",[(r["id"],r["x"]) for r in rows])
    cases=[]
    for kind in ("coalesce_false_eq","nullif_eq"):
        plan={"kind":kind,"target":1,"excluded":None if kind=="coalesce_false_eq" else 2,"rows":rows}
        original="COALESCE(x=1,FALSE)" if kind=="coalesce_false_eq" else "NULLIF(x,2)=1"
        obs={k:{"ids":[r[0] for r in con.execute("SELECT id FROM t WHERE "+expr+" ORDER BY id").fetchall()]}
             for k,expr in (("original",original),("equality","x=1"))}
        for value in obs.values():assert review(plan,value)["matched"]
        cases.append({"plan":plan,"observations":obs})
    con.close()
    return {"cases":cases}


if __name__=="__main__":
    if sys.argv[1:]==["--demo"]:result=demo()
    elif not sys.argv[1:]:result=run()
    else:raise SystemExit("unknown argument")
    print(json.dumps(result,sort_keys=True,indent=2))
