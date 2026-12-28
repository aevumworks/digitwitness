"""Actual Arrow/pandas conversions with a Python integer oracle."""
import json
import numpy as np
import pandas as pd
import pyarrow as pa
from arrow_int64_exact import exact_integer_array


def compare(result,expected):
    if len(result)!=len(expected):
        raise ValueError("length changed")
    lost=changed=0
    for value,want in zip(result,expected):
        if pd.isna(value):
            if want is not None:
                lost+=1
        elif want is None or int(value)!=want:
            changed+=1
    return {"lost":lost,"changed":changed}


def replay():
    # Invented integer boundaries, not identifiers from a user database.
    values=[0,1,-1,2**53-1,2**53,2**53+1,2**53+2,2**53+3,-2**53-1,
            -2**53-3,2**63-1,-2**63,None]
    cases=[]
    rows=[]
    for shift in range(8):
        # Offset across all bitmap positions, plus independent chunk offsets.
        raw=pa.array([5]*shift+values+[7],type=pa.int64())
        sliced=raw.slice(shift,len(values))
        rows.append((f"offset{shift}",sliced))
        rows.append((f"chunks{shift}",pa.chunked_array([sliced.slice(0,5),
               pa.array([],type=pa.int64()),sliced.slice(5,8)],type=pa.int64())))
    rows.extend([("no_null",pa.array(values[:-1],type=pa.int64())),
                 ("empty",pa.array([],type=pa.int64())),
                 ("all_null",pa.array([None]*11,type=pa.int64())),
                 ("stress",pa.chunked_array([pa.array([None if i%13==0 else 2**53+i for i in range(j,j+512)],type=pa.int64()) for j in range(0,4096,512)]))])
    stress_values=[None if i%13==0 else 2**53+i for i in range(4096)]
    rows.extend([("stress_single", pa.array(stress_values,type=pa.int64())),
                 ("stress_without_nulls",pa.array([v for v in stress_values if v is not None],type=pa.int64())),
                 ("positive_only",pa.array([2**53+1,2**53+2,None],type=pa.int64())),
                 ("negative_only",pa.array([-2**53-1,-2**53-2,None],type=pa.int64()))])
    for name,array in rows:
        oracle=array.to_pylist()
        result=exact_integer_array(array)
        safe=compare(result,oracle)
        assert safe=={"lost":0,"changed":0} and str(result.dtype)=="Int64"
        try:
            normal=pd.Series(array,dtype="int64[pyarrow]").astype("Int64")
            baseline=compare(normal,oracle)
        except (TypeError,ValueError,OverflowError) as exc:
            baseline={"exception":type(exc).__name__}
        alternative=compare(pd.array(oracle,dtype="Int64"),oracle)
        cases.append({"name":name,"rows":len(array),"baseline":baseline,"exact_buffer_adapter":safe,"python_list_control":alternative})
    return {"pandas":pd.__version__,"numpy":np.__version__,"pyarrow":pa.__version__,"cases":cases}


if __name__=="__main__":
    print(json.dumps(replay(),sort_keys=True,indent=2))
