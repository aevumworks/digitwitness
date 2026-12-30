"""Native Arrow -> pandas -> Arrow list and exact integer preservation."""
import hashlib,json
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
if __name__=="__main__":print(json.dumps(replay(),indent=2,sort_keys=True))
