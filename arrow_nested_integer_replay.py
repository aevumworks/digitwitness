"""Native Arrow -> pandas -> Arrow list and exact integer preservation."""
import argparse,hashlib,json,sys
from pathlib import Path
from nested_integer_receipt import decode,review

def capture(a):
    import pyarrow as pa
    t=a.type
    if len(a)>100000:raise ValueError("bounded roster")
    if pa.types.is_fixed_size_list(t):c,s="fixed_size_list",t.list_size
    elif pa.types.is_large_list(t):c,s="large_list",None
    elif pa.types.is_list(t):c,s="list",None
    else:raise ValueError("list column required")
    if len(a.values)>100000:raise ValueError("bounded leaf roster")
    if t.value_type==pa.int64():v="int64"
    elif t.value_type==pa.uint64():v="uint64"
    elif t.value_type==pa.float64():v="float64"
    else:raise ValueError("unsupported leaf type")
    rows=[None if row is None else [None if x is None else x.hex() if v=="float64" else str(x) for x in row] for row in a.to_pylist()]
    data=json.dumps({"container":c,"size":s,"value_type":v,"rows":rows},sort_keys=True,separators=(",",":")).encode()
    decode(data)
    return data

def replay():
    import pandas as pd,pyarrow as pa,numpy as np
    cases=[]
    for leaf in (pa.int64(),pa.uint64()):
        high=2**53+1;other=-(2**53+3) if leaf==pa.int64() else 2**63+1
        for cont in ("list","large_list","fixed_size_list"):
            typ=pa.list_(leaf) if cont=="list" else pa.large_list(leaf) if cont=="large_list" else pa.list_(leaf,2)
            for child_nulls in (False,True):
                values=[None,[None,None] if child_nulls else [1,2],[high,None if child_nulls else 3],[other,0]]
                if cont!="fixed_size_list":values.insert(1,[])
                source=pa.table({"values":pa.array(values,type=typ)})
                expected=capture(source.column(0).chunk(0));pin=hashlib.sha256(expected).hexdigest()
                for mode in ("default","arrow_dtype"):
                    dataframe=source.to_pandas(types_mapper=pd.ArrowDtype if mode=="arrow_dtype" else None)
                    for explicit in (False,True):
                        b=pa.Table.from_pandas(dataframe,schema=source.schema if explicit else None,preserve_index=False)
                        actual=capture(b.column(0).chunk(0));r=review(expected,actual,pin)
                        row={"leaf":str(leaf),"container":cont,"child_nulls":child_nulls,
                             "mode":mode,"explicit_schema":explicit,**r}
                        # Independent actual Python int/float comparison is exact
                        # for large integer versus float, unlike coerced arrays.
                        got=b.column(0).to_pylist()
                        if r["numeric_rows_match"]!=(values==got) or r["schema_matches"]!=(typ==b.schema.field(0).type):
                            raise ValueError("independent native comparison differs")
                        cases.append(row)
    return {"pyarrow":pa.__version__,"pandas":pd.__version__,"numpy":np.__version__,"cases":cases,
            "schema_matched_but_value_changed":sum(x["schema_matches"] and not x["numeric_rows_match"] for x in cases)}
def capture_ipc(path,column):
    """Trusted small local IPC file, one selected named column in batch order."""
    import pyarrow as pa
    if not path.is_file() or not 0<path.stat().st_size<=16*1024*1024:
        raise ValueError("trusted small IPC file required")
    with path.open("rb") as f:
        reader=pa.ipc.open_file(f)
        if reader.schema.names.count(column)!=1 or reader.num_record_batches>1000:
            raise ValueError("unique selected column and bounded batches required")
        index=reader.schema.get_field_index(column)
        result=json.loads(capture(pa.array([],type=reader.schema.field(index).type)))
        count=0
        for i in range(reader.num_record_batches):
            current=json.loads(capture(reader.get_batch(i).column(index)))
            if any(result[k]!=current[k] for k in ("container","size","value_type")):
                raise ValueError("inconsistent batch declaration")
            result["rows"].extend(current["rows"])
            count+=sum(len(row) for row in current["rows"] if row is not None)
            if len(result["rows"])>100000 or count>100000:
                raise ValueError("bounded combined roster required")
    data=json.dumps(result,sort_keys=True,separators=(",",":")).encode()
    decode(data)
    return data

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--capture-ipc",type=Path)
    p.add_argument("--column")
    a=p.parse_args()
    if a.capture_ipc is None:
        if a.column is not None:p.error("--column requires --capture-ipc")
        print(json.dumps(replay(),indent=2,sort_keys=True))
    else:
        if not a.column:p.error("--capture-ipc requires --column")
        try:sys.stdout.buffer.write(capture_ipc(a.capture_ipc,a.column))
        except (OSError,ValueError,TypeError,OverflowError):p.exit(2,"IPC capture unavailable\n")
    return 0
if __name__=="__main__":raise SystemExit(main())
