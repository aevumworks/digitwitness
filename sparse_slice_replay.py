"""CPU-only sparse slicing, verifying both values and explicit stored identity."""
import itertools, json, tracemalloc, time
import numpy as np
import pandas as pd
from pandas.arrays import SparseArray
from pandas._libs.sparse import IntIndex
from sparse_slice_receipt import project

def make(n,pos,values,kind,fill):
    pos=np.asarray(pos,dtype=np.int32); values=np.asarray(values,dtype=np.int64)
    if hasattr(SparseArray,"from_indices"):
        return SparseArray.from_indices(values,indices=pos,length=n,fill_value=fill,kind=kind)
    index=IntIndex(n,pos)
    if kind=="block": index=index.to_block_index()
    return SparseArray(values,sparse_index=index,fill_value=fill)

def exact(a,slc):
    pos=a.sp_index.to_int_index().indices.tolist()
    n,pairs=project(len(a),pos,slc)
    return make(n,[p for p,i in pairs],[a.sp_values[i] for p,i in pairs],a.kind,a.fill_value)

def state(a):
    return (len(a),a.kind,str(a.dtype),a.sp_index.to_int_index().indices.tolist(),a.sp_values.tolist())

def replay():
    report={"pandas":pd.__version__,"numpy":np.__version__,"cases":0,"native_value_mismatch":0,"native_storage_mismatch":0,"project_mismatch":0}
    for n,kind,fill in itertools.product((0,1,8,17),("integer","block"),(0,-3)):
        pos=list(range(0,n,2))
        vals=[fill if i%3==0 else i+5 for i in range(len(pos))]
        a=make(n,pos,vals,kind,fill)
        for start,stop,step in itertools.product((None,-24,-1,0,3,20),(None,-24,-1,0,5,20),(-5,-2,-1,1,2,5)):
            slc=slice(start,stop,step)
            orig=list(range(n))[slc]
            pairs=[(i,pos.index(p)) for i,p in enumerate(orig) if p in pos]
            want=(len(orig),kind,str(a.dtype),[p for p,i in pairs],[vals[i] for p,i in pairs])
            target=[vals[pos.index(p)] if p in pos else fill for p in orig]
            native=a[slc];control=exact(a,slc)
            report["cases"]+=1
            report["native_value_mismatch"]+=native.to_dense().tolist()!=target
            report["native_storage_mismatch"]+=state(native)!=want
            report["project_mismatch"]+=state(control)!=want or control.to_dense().tolist()!=target
    return report

def measure():
    a=make(2_000_000,range(0,2_000_000,4000),range(500),"integer",-1)
    slc=slice(3900,4300,2)
    out={}
    for name,fn in (("native",lambda:a[slc]),("project",lambda:exact(a,slc))):
        fn();tracemalloc.start();t=time.perf_counter();res=fn();ms=(time.perf_counter()-t)*1000;_,peak=tracemalloc.get_traced_memory();tracemalloc.stop()
        out[name]={"peak_bytes":peak,"ms":round(ms,3),"length":len(res),"stored":res.sp_index.npoints}
    return out

if __name__=="__main__":
    import sys
    print(json.dumps(measure() if "--measure" in sys.argv else replay(),sort_keys=True,indent=2))
