"""Actual IPC capture, independent receipt and local synthetic file trial."""
import hashlib,json,subprocess,sys,tempfile
from pathlib import Path
from arrow_nested_integer_replay import capture
ROOT=Path(__file__).resolve().parent

def trial():
    import pyarrow as pa,pandas as pd
    source=pa.table({"items":pa.array([None,[],[2**53+1,None],[-(2**53+3),0]],type=pa.large_list(pa.int64()))})
    with tempfile.TemporaryDirectory(prefix="nested-ipc-") as td:
        d=Path(td);before={}
        def write(name,table,batch):
            p=d/name
            with p.open("wb") as f:
                with pa.ipc.new_file(f,table.schema) as w:
                    w.write_table(table,max_chunksize=batch)
            before[p]=hashlib.sha256(p.read_bytes()).hexdigest()
            return p
        def run(script,*args):
            return subprocess.run([sys.executable,"-B",str(ROOT/script),*map(str,args)],capture_output=True,check=False)
        cases=[]
        sourcefile=write("source.arrow",source,2)
        approved=run("arrow_nested_integer_replay.py","--capture-ipc",sourcefile,"--column","items")
        assert approved.returncode==0 and approved.stdout==capture(source.column(0).chunk(0))
        pin=hashlib.sha256(approved.stdout).hexdigest()
        approvedpath=d/"approved.json";approvedpath.write_bytes(approved.stdout)
        sets=[("rebatched",source,1,0),
              ("rounded",pa.Table.from_pandas(source.to_pandas(),schema=source.schema,preserve_index=False),3,1),
              ("arrow_dtype",pa.Table.from_pandas(source.to_pandas(types_mapper=pd.ArrowDtype),schema=source.schema,preserve_index=False),1,0),
              ("reordered",source.take(pa.array([1,0,2,3])),2,1)]
        for name,t,batch,verdict in sets:
            p=write(name+".arrow",t,batch)
            cap=run("arrow_nested_integer_replay.py","--capture-ipc",p,"--column","items")
            assert cap.returncode==0 and cap.stdout==capture(t.column(0).combine_chunks())
            observed=d/(name+".json");observed.write_bytes(cap.stdout)
            r=run("nested_integer_receipt.py",approvedpath,observed,"--require-approved-sha256",pin)
            assert r.returncode==verdict
            result=json.loads(r.stdout)
            cases.append({"case":name,"exit":r.returncode,
                          **{k:result[k] for k in ("schema_matches","numeric_rows_match","null_topology_matches","different_rows")}})
        missing=run("arrow_nested_integer_replay.py","--capture-ipc",sourcefile,"--column","unknown")
        assert missing.returncode==2 and not missing.stdout
        empty_controls=0
        for j,t in enumerate((pa.list_(pa.int64()),pa.large_list(pa.uint64()),pa.list_(pa.int64(),2))):
            table=pa.table({"items":pa.array([],type=t)})
            path=write(f"empty-{j}.arrow",table,1)
            cap=run("arrow_nested_integer_replay.py","--capture-ipc",path,"--column","items")
            assert cap.returncode==0 and cap.stdout==capture(pa.array([],type=t))
            empty_controls+=1
        duplicate=write("duplicate.arrow",pa.Table.from_arrays([source.column(0),source.column(0)],names=["items","items"]),2)
        duplicate_result=run("arrow_nested_integer_replay.py","--capture-ipc",duplicate,"--column","items")
        assert duplicate_result.returncode==2 and not duplicate_result.stdout
        unchanged=all(hashlib.sha256(p.read_bytes()).hexdigest()==h for p,h in before.items())
        assert unchanged
        return {"pyarrow":pa.__version__,"pandas":pd.__version__,"cases":cases,"source_files_unchanged":unchanged,"missing_column_exit":missing.returncode,"duplicate_column_exit":duplicate_result.returncode,"empty_controls":empty_controls}
if __name__=="__main__": print(json.dumps(trial(),indent=2,sort_keys=True))
