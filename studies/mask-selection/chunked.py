import json,time,tracemalloc,statistics,gc
import numpy as np
from bounded_mask_take import select
rng=np.random.default_rng(1541)
rows=[]
def compare(xs,ys):
    assert len(xs)==len(ys)
    assert all(x.dtype==y.dtype and x.shape==y.shape and x.tobytes()==y.tobytes() for x,y in zip(xs,ys))
def timed(fn):
    values=[]
    for _ in range(4):
        t=time.perf_counter_ns();out=fn();values.append(time.perf_counter_ns()-t);del out
    return statistics.median(values)
def peak(fn):
    gc.collect();tracemalloc.start();out=fn();_,p=tracemalloc.get_traced_memory();tracemalloc.stop();del out
    return p
for n in (1000000,):
 for col in (1,4):
  x=[rng.normal(size=n).astype(np.float64) if i%2==0 else rng.integers(-1000,1000,size=n,dtype=np.int32) for i in range(col)]
  for pattern in ("random","block"):
   for d in (.1,.5,.9):
    m=rng.random(n)<d if pattern=="random" else np.arange(n)<int(n*d)
    direct=lambda:[a[m] for a in x]
    def shared():
        ix=np.flatnonzero(m)
        return [a.take(ix) for a in x]
    baseline=direct()
    compare(baseline,shared())
    r={"columns":col,"mask":pattern,"density":d,"selected":int(m.sum()),"timings":{}}
    methods=[("direct",direct),("shared",shared),("chunk64k",lambda:select(x,m,max_index_bytes=65536*8)[0]),("chunk256k",lambda:select(x,m,max_index_bytes=262144*8)[0])]
    times={name:[] for name,_ in methods}
    for name,func in methods:compare(baseline,func())
    for k in range(6):
        order=methods[k%4:]+methods[:k%4]
        for name,func in order:
            t=time.perf_counter_ns();out=func();times[name].append(time.perf_counter_ns()-t);del out
    for name,func in methods:r["timings"][name]={"ns":statistics.median(times[name]),"peak_bytes":peak(func)}
    z,receipt=select(x,m,max_index_bytes=65536*8)
    assert receipt["index_bytes_peak"]<=65536*8
    r["chunk64k"]=receipt;rows.append(r)
print(json.dumps({"numpy":np.__version__,"rows":rows},sort_keys=True,indent=2))
