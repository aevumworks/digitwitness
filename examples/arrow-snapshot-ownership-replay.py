"""Controlled NumPy source mutation, Arrow conversion, and explicit owned copy."""
import itertools
import json
from pathlib import Path
import sys
import pyarrow as pa
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from arrow_snapshot_ownership import owned_snapshot,assess

def trial(dtype,layout,method):
    x=np.array([1,2,3,4,5,6],dtype=dtype)
    native_dtype=x.dtype
    masked=layout=="null"
    a=pa.array(x,mask=np.array([False,True,False,False,True,False]) if masked else None)
    index=0
    if layout=="slice":
        a=a.slice(1,4);index=1
    elif layout=="chunked-one":a=pa.chunked_array([a])
    elif layout=="chunked-two":a=pa.chunked_array([a.slice(0,2),a.slice(2)])
    expected=x.copy()
    if masked:expected[[1,4]]=np.datetime64("NaT") if native_dtype.kind=="M" else np.timedelta64("NaT")
    if layout=="slice":expected=expected[1:5]
    result=np.array(a,copy=True) if method=="native" else owned_snapshot(a)
    # Check exact bit pattern and dtype on the trusted synthetic source.
    before=result.tobytes()
    correct=result.dtype==expected.dtype and result.shape==expected.shape and before==expected.tobytes()
    shared=bool(np.shares_memory(x,result));writeable=bool(result.flags.writeable)
    # This source buffer belongs solely to this diagnostic trial.
    x.view(np.int64)[index]=99
    changed=result.tobytes()!=before
    source_before=x.tobytes()
    if writeable:result.view(np.int64)[0]=77
    write_changed=x.tobytes()!=source_before
    return assess(shared,writeable,changed,write_changed,correct)

def observe():
    dtypes=["int64","float64"]+[f"{kind}64[{unit}]" for kind in ("datetime","timedelta") for unit in ("s","ms","us","ns")]
    cases={}
    for dtype,layout in itertools.product(dtypes,("full","slice","chunked-one","chunked-two","null")):
        if layout=="null" and dtype in ("int64","float64"):continue
        a=trial(dtype,layout,"native");b=trial(dtype,layout,"owned")
        assert b["matches"],(dtype,layout,b)
        cases[dtype+"/"+layout]={"native":a,"owned":b}
    return {"arrow":pa.__version__,"numpy":np.__version__,"cases":cases}
if __name__=="__main__":print(json.dumps(observe(),sort_keys=True,indent=2))
