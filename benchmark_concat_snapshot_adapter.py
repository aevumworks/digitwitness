"""Compare all-copy versus selective staging on ordinary synthetic vectors."""
import json
import statistics
import time
import tracemalloc
from concat_snapshot_adapter import concatenate_snapshot

def trial(n,scenario,mode,measure_memory):
    import numpy as np
    out=np.arange(n,dtype=np.int64)
    left=np.arange(n//2,dtype=np.int64)+n
    right=np.arange(n-n//2,dtype=np.int64)+2*n
    parts={"disjoint":(left,right),"mixed":(left,out[:n-n//2]),"overlap":(out[n//2:],out[:n//2])}[scenario]
    expected=np.concatenate(parts)
    if measure_memory:tracemalloc.start()
    start=time.perf_counter()
    if mode=="all-copy":result=np.concatenate(tuple(x.copy() for x in parts),out=out)
    else:result=concatenate_snapshot(parts,out)
    elapsed=time.perf_counter()-start
    if measure_memory:
        _,peak=tracemalloc.get_traced_memory();tracemalloc.stop()
    else:peak=None
    if result is not out or not np.array_equal(out,expected):raise AssertionError("wrong output")
    return elapsed,peak

def run(n=1000000,repeats=5):
    import numpy as np
    if not 2<=n<=1000000 or n%2 or not 1<=repeats<=10:raise ValueError("bounded even vector")
    rows=[]
    for scenario in ("disjoint","mixed","overlap"):
        samples={m:[] for m in ("all-copy","selective")}
        peaks={m:[] for m in samples}
        for i in range(repeats):
            order=list(samples) if i%2==0 else list(reversed(samples))
            for m in order:
                sec,_=trial(n,scenario,m,False);samples[m].append(sec)
                _,peak=trial(n,scenario,m,True);peaks[m].append(peak)
        rows.append({"scenario":scenario,"results":{m:{"median_seconds":statistics.median(samples[m]),"median_extra_traced_bytes":statistics.median(peaks[m])} for m in samples}})
    return {"numpy":np.__version__,"items":n,"repeats":repeats,"rows":rows}
if __name__=="__main__":print(json.dumps(run(),indent=2,sort_keys=True))
