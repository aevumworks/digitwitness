"""Compare normal, disabled clustering, and unique binding with real Polars."""
import hashlib
import itertools
import json
import random
import subprocess
import sys
import tempfile
from pathlib import Path

from snapshot_stage_compile import compile_query
from snapshot_stage_receipt import evaluate,receipt

def digest(obj):
    return hashlib.sha256(json.dumps(obj,sort_keys=True,ensure_ascii=True,separators=(",",":")).encode()).hexdigest()

def native_query(pl,rows,stages):
    q=pl.LazyFrame(rows,schema={name:pl.Int64 for name in rows[0]})
    for stage in stages:
        entries=[]
        for name,e in stage.items():
            if e[0]=="literal":expr=pl.lit(e[1],dtype=pl.Int64)
            elif e[0]=="column":expr=pl.col(e[1])
            elif e[0]=="offset":expr=pl.col(e[1])+e[2]
            else:expr=pl.col(e[1])+pl.col(e[2])
            entries.append(expr.alias(name))
        q=q.with_columns(*entries)
    return q

def replay():
    import polars as pl
    records=[]
    namesets=(("a","b","c"),("输入","分组","合计"),("left","right","sum"),("X","x","z"),("__snapshot_version_1","__snapshot_version_2","__snapshot_version_3"))
    plans=[]
    for a,b,c in namesets:
        rows=[{a:1,b:10},{a:-7,b:9},{a:None,b:3},{a:8,b:None}]
        for offset in (1,-3):
            exprs={a:["offset",a,offset],b:["column",a],c:["add",c,b]}
            for order in itertools.permutations(exprs):
                plans.append((rows,[{c:["literal",0]},{k:exprs[k] for k in order}],"cluster"))
    rng=random.Random(31958)
    for n in range(24):
        rows=[{"a":rng.choice([None,1,3,-4]),"b":rng.choice([None,5,-2,9]),"c":0} for _ in range(8)]
        stages=[]
        for _ in range(1+n%8):
            stage={}
            for name in rng.sample(["a","b","c"],3):
                op=rng.choice(["column","offset","add","literal"])
                x,y=rng.choice(["a","b","c"]),rng.choice(["a","b","c"])
                stage[name]={"column":[op,x],"offset":[op,x,rng.randint(-3,3)],"add":[op,x,y],"literal":[op,rng.choice([None,2,-3])]}[op]
            stages.append(stage)
        plans.append((rows,stages,"seeded"))
    for rows,stages,kind in plans:
        q=native_query(pl,rows,stages)
        compiled=compile_query(rows,stages)
        for engine in ("auto","streaming"):
            default=q.collect(engine=engine).to_dicts()
            control=q.collect(engine=engine,optimizations=pl.QueryOptFlags(cluster_with_columns=False)).to_dicts()
            unique=compiled.collect(engine=engine).to_dicts()
            matches=[receipt(rows,stages,x)["matched"] for x in (default,control,unique)]
            assert matches[1:]==[True,True],(kind,engine,stages)
            records.append({"kind":kind,"engine":engine,"matches":matches,"output":digest(unique)})
    cli=[]
    with tempfile.TemporaryDirectory() as d:
        root=Path(d)
        for index,(rows,stages,kind) in enumerate(plans[::17]):
            plan=root/f"{index}.json"; out=root/f"{index}.out.json"
            raw=json.dumps({"rows":rows,"stages":stages},ensure_ascii=True).encode()
            plan.write_bytes(raw)
            cmd=[sys.executable,"snapshot_stage_compile.py",str(plan),str(out),"--plan-sha256",hashlib.sha256(raw).hexdigest()]
            result=subprocess.run(cmd,capture_output=True,timeout=30)
            assert result.returncode==0,result.stderr
            data=out.read_bytes()
            assert receipt(rows,stages,json.loads(data))["matched"]
            assert subprocess.run(cmd,capture_output=True,timeout=30).returncode==2
            assert out.read_bytes()==data and plan.read_bytes()==raw
            cli.append({"kind":kind,"output":hashlib.sha256(data).hexdigest(),"existing_refused":True})
    return {"polars":pl.__version__,"cases":len(records),"normal_mismatches":sum(not r["matches"][0] for r in records),"disabled_mismatches":sum(not r["matches"][1] for r in records),"unique_mismatches":sum(not r["matches"][2] for r in records),"records_sha256":digest(records),"cli":cli}

if __name__=="__main__":
    print(json.dumps(replay(),sort_keys=True,indent=2))
