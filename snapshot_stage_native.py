"""Native Polars projection clustering against independent snapshot semantics."""
import itertools
import json
import hashlib
from snapshot_stage_receipt import receipt,evaluate

def replay():
    import polars as pl
    cases=[]
    for a,b,c in (("a","b","c"),("输入","分组","合计"),("left","right","sum"),("X","x","z")):
        rows=[{a:1,b:10},{a:-7,b:9},{a:None,b:3},{a:8,b:None}]
        for offset in (1,-3):
            exprs={a:["offset",a,offset],b:["column",a],c:["add",c,b]}
            for order in itertools.permutations(exprs):
                stage={k:exprs[k] for k in order}
                stages=[{c:["literal",0]},stage]
                q=pl.LazyFrame(rows).with_columns(**{c:pl.lit(0)})
                def native(e):
                    if e[0]=="column":return pl.col(e[1])
                    if e[0]=="offset":return pl.col(e[1])+e[2]
                    return pl.col(e[1])+pl.col(e[2])
                q=q.with_columns(**{k:native(v) for k,v in stage.items()})
                for engine in ("auto","streaming"):
                    got=q.collect(engine=engine).to_dicts()
                    alt=q.collect(engine=engine,optimizations=pl.QueryOptFlags(cluster_with_columns=False)).to_dicts()
                    default=receipt(rows,stages,got);control=receipt(rows,stages,alt)
                    assert control["matched"]
                    cases.append({"names":[a,b,c],"offset":offset,"order":order,"engine":engine,"default":default,"control":control})
    return {"cases":len(cases),"default_mismatches":sum(not r["default"]["matched"] for r in cases),
            "control_mismatches":sum(not r["control"]["matched"] for r in cases),
            "sha256":hashlib.sha256(json.dumps(cases,sort_keys=True,ensure_ascii=True,separators=(",",":")).encode()).hexdigest(),"example":cases[0]}
if __name__=="__main__":print(json.dumps(replay(),sort_keys=True,ensure_ascii=True,indent=2))
