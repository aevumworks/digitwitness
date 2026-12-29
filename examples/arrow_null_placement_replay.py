import json
import pandas as pd
import pyarrow as pa
import numpy as np
from collections import Counter
from itertools import product
from arrow_int64_exact import exact_integer_array, exact_unsigned_integer_array

def scalar_values(values):
    return [None if pd.isna(x) else int(x) for x in values]

def safe(s, target):
    return pd.array(s.tolist(), dtype=target)

def run():
    results=[]
    for dtype, stride, pattern, chunked in product(("int64","uint64","int32"), (1,3), ("none","start","middle","end","all"), (False,True)):
        base=2**53 if dtype!="int32" else 2**30
        values=[base+i*stride for i in range(-3,4)]
        if pattern=="all": values=[None]*len(values)
        elif pattern!="none": values[{"start":0,"middle":3,"end":6}[pattern]]=None
        arrow_type=getattr(pa,dtype)()
        arr=pa.chunked_array([pa.array(values[:3],type=arrow_type),pa.array(values[3:],type=arrow_type)]) if chunked else pa.array(values,type=arrow_type)
        s=pd.Series(arr,dtype=f"{dtype}[pyarrow]")
        target=dtype[0].upper()+dtype[1:] if dtype!="uint64" else "UInt64"
        exact=scalar_values(safe(s,target))
        if exact!=values: raise RuntimeError("exact bridge failed")
        if dtype in ("int64","uint64"):
            adapter = exact_unsigned_integer_array if dtype=="uint64" else exact_integer_array
            if scalar_values(adapter(arr)) != values: raise RuntimeError("buffer adapter failed")
        try:
            actual=scalar_values(s.astype(target))
            direct="exact" if actual==values else "changed"
        except Exception as e:
            direct=type(e).__name__
        try:
            bridge=scalar_values(pd.array(s.to_numpy(),dtype=target))
            numeric_bridge="exact" if bridge==values else "changed"
        except Exception as e:
            numeric_bridge=type(e).__name__
        results.append(dict(dtype=dtype,stride=stride,pattern=pattern,chunked=chunked,direct=direct,numpy_bridge=numeric_bridge,scalar_bridge="exact",buffer_adapter="exact" if dtype in ("int64","uint64") else "not_applicable"))
    print(json.dumps({"versions":{"pandas":pd.__version__,"numpy":np.__version__,"pyarrow":pa.__version__},"total":len(results),"direct":dict(Counter(r["direct"] for r in results)),"numpy_bridge":dict(Counter(r["numpy_bridge"] for r in results)),"scalar_bridge":dict(Counter(r["scalar_bridge"] for r in results)),"cases":results},sort_keys=True,indent=2))
if __name__=="__main__":run()
