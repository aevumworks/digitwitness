"""Native single-file projection trial with invented column names and values."""
import json
import tempfile
from pathlib import Path
import pyarrow as pa
import pyarrow.parquet as pq

def layouts():
    col=lambda offset:pa.array([offset,None,offset+1,offset+2],type=pa.int64())
    nested=pa.array([{"b":3,"c":4},None,{"b":5,"c":None},{"b":6,"c":7}])
    deep=pa.array([{"b":{"c":3}},None,{"b":{"c":5}},{"b":None}])
    return {
        "literal_only":pa.table({"a.b":col(10),"z":col(20)}),
        "nested_only":pa.table({"a":nested,"z":col(20)}),
        "collision":pa.table({"a.b":col(10),"a":nested,"z":col(20)}),
        "collision_reversed":pa.table({"a":nested,"a.b":col(10),"z":col(20)}),
        "deep_collision":pa.table({"a.b.c":col(10),"a":deep,"a.b":col(30),"z":col(20)}),
        "prefix_literal":pa.table({"a":col(10),"a.b":col(30),"a.b.c":col(30),"z":col(20)}),
    }

def signature(t):
    return {"fields":[[f.name,str(f.type)] for f in t.schema],
            "rows":t.to_pylist(),"row_count":t.num_rows}

def main():
    results=[]
    with tempfile.TemporaryDirectory() as tmp:
        for label,table in layouts().items():
            path=Path(tmp)/"sample.parquet"
            pq.write_table(table,path,row_group_size=2)
            f=pq.ParquetFile(path)
            try:
                names=table.schema.names
                selectors=[[i] for i in names]+[list(reversed(names)),names[::2]]
                for select in selectors:
                    positions=[names.index(x) for x in select]
                    for route in ("file_read","row_group","iter_batches","dataset_read","full_then_select","batch_then_select"):
                        target=table.slice(2,2) if route=="row_group" else table
                        expected=signature(target.select(positions))
                        try:
                            if route=="file_read":t=f.read(columns=select)
                            elif route=="row_group":t=f.read_row_group(1,columns=select)
                            elif route=="iter_batches":t=pa.Table.from_batches(list(f.iter_batches(2,columns=select)))
                            elif route=="dataset_read":t=pq.read_table(path,columns=select)
                            elif route=="full_then_select":t=f.read().select(positions)
                            else:t=pa.Table.from_batches([b.select(positions) for b in f.iter_batches(2)])
                            actual=signature(t)
                            result="match" if actual==expected else "mismatch"
                        except Exception as ex:
                            actual={"error_type":type(ex).__name__};result="error"
                        results.append({"layout":label,"requested":select,"route":route,"expected":expected,"actual":actual,"result":result})
            finally:f.close()
    counts={}
    for r in results:
        k=r["route"];v=r["result"]
        counts.setdefault(k,{"match":0,"mismatch":0,"error":0})[v]+=1
    print(json.dumps({"pyarrow":pa.__version__,"counts":counts,"trials":results},ensure_ascii=False,sort_keys=True,separators=(",",":")))

if __name__=="__main__":main()
