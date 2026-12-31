"""Actual synchronous Dask store on independent NumPy destinations."""
import itertools
import json
import hashlib
import sys
from array_destination_receipt import record,review

def run():
    import dask,dask.array as da,numpy as np
    rows=[]
    for count,chunks,mode,initial in itertools.product((2,3,4),(2,8),("same-object","equal-separate","different"),("equal","different")):
        values=[np.arange(8,dtype=np.int64)+10+(i*10 if mode=="different" else 0) for i in range(count)]
        if mode=="same-object":
            x=da.from_array(values[0],chunks=chunks);sources=[x]*count
        else:sources=[da.from_array(v.copy(),chunks=chunks) for v in values]
        ids=[f"target-{i}" for i in range(count)]
        plan=[{"id":k,**record(v)} for k,v in zip(ids,values)]
        def targets():return [np.full(8,-i if initial=="different" else 0,dtype=np.int64) for i in range(count)]
        native=targets();separate=targets()
        with dask.config.set(scheduler="synchronous"):
            da.store(sources,native)
            for source,target in zip(sources,separate):da.store(source,target)
        verdict=review(plan,list(zip(ids,native)));control=review(plan,list(zip(ids,separate)))
        assert control["match"],(count,chunks,mode,initial,control)
        assert all(np.array_equal(v,orig) for v,orig in zip(values,[np.arange(8,dtype=np.int64)+10+(i*10 if mode=="different" else 0) for i in range(count)]))
        rows.append(dict(count=count,chunks=chunks,source=mode,initial=initial,native=verdict,separate=control))
    return {"dask":dask.__version__,"numpy":np.__version__,"rows":rows}
def summary(r):
    rows=r["rows"]
    return {"dask":r["dask"],"numpy":r["numpy"],"cases":len(rows),"native_failures":sum(not x["native"]["match"] for x in rows),
            "changed_targets":sum(len(x["native"]["changed_ids"]) for x in rows),
            "separate_failures":sum(not x["separate"]["match"] for x in rows),
            "rows_sha256":hashlib.sha256(json.dumps(rows,sort_keys=True,separators=(",",":")).encode()).hexdigest()}
if __name__=="__main__":
    r=run();print(json.dumps(summary(r) if "--summary" in sys.argv else r,sort_keys=True,indent=2))
