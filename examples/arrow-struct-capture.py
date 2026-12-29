"""Actual conversion outputs for the no-install source identity reviewer."""
import hashlib
import json
from pathlib import Path
import sys
import pyarrow as pa
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from arrow_struct_identity import from_arrow

def encode(x):return (json.dumps(x,sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False)+"\n").encode()
def capture():
    cases={
        "ordinary":(["n","m"],[[1,2,3],[4,5,6]],[True]*3),
        "nul":(["a\0b","a\0c"],[[1,None,3],[4,5,6]],[True,False,True]),
        "int64":(["整数"],[[2**53+1,None,2**63-1]],[True]*3),
        "parent-null":(["a\0b","a\0c"],[[1,2,3],[4,5,6]],[False]*3),
    }
    out={}
    for label,(names,columns,validity) in cases.items():
        ids=[f"row-{i+1}" for i in range(len(validity))]
        plan=dict(schema="arrow-struct-plan-v1",row_ids=ids,names=names,columns=columns,validity=validity)
        pin=hashlib.sha256(encode(plan)).hexdigest()
        a=pa.StructArray.from_arrays([pa.array(c,type=pa.int64()) for c in columns],names=names,mask=pa.array([not v for v in validity]))
        paths={"pylist":a.to_pylist(),"numpy":a.to_numpy(zero_copy_only=False).tolist(),"asarray":np.asarray(a).tolist(),"pandas":a.to_pandas().tolist(),"positional":from_arrow(a)}
        out[label]={"plan":plan}
        for name,values in paths.items():
            out[label][name]=dict(schema="arrow-struct-rows-v1",plan_sha256=pin,rows=[dict(id=i,value=v) for i,v in zip(ids,values)])
    return out
if __name__=="__main__":sys.stdout.buffer.write(encode(capture()))
