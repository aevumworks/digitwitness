import numpy as np, time, statistics, json, tracemalloc, platform
rng=np.random.default_rng(42)
rows=[]
for n in (10000,1000000):
 for dtype in (np.float64,np.int32):
  x=np.arange(n,dtype=dtype)
  for p in (0.01,0.1,0.5,0.9,1.0):
   for kind in ('random','contiguous'):
    m=(rng.random(n)<p) if kind=='random' else (np.arange(n)<int(n*p))
    expected=x[m]; got=x.take(m.nonzero()[0]); assert np.array_equal(expected,got)
    times=[[],[]]; fns=(lambda:x[m],lambda:x.take(m.nonzero()[0]))
    for i in range(8):
     for j in (range(2) if i%2==0 else (1,0)):
      t=time.perf_counter_ns(); r=fns[j](); times[j].append(time.perf_counter_ns()-t)
    peaks=[]
    for fn in fns:
     tracemalloc.start(); r=fn(); peaks.append(tracemalloc.get_traced_memory()[1]); tracemalloc.stop()
    rows.append(dict(n=n,dtype=str(x.dtype),pattern=kind,density=p,selected=int(m.sum()),mask_ns=statistics.median(times[0]),take_ns=statistics.median(times[1]),mask_peak=peaks[0],take_peak=peaks[1]))
# Exact ordered byte control on float payloads, including signed zero,
# NaN payloads, infinities, reversed and strided views; no mutation.
control=np.array([0,2**63,0x7ff8000000000001,0x7ff8000000000002,0x7ff0000000000000,0xfff0000000000000,0x3ff0000000000000],dtype=np.uint64).view(np.float64)
checks=0
for view in (control,control[::-1],control[::2]):
 for bits in range(1<<len(view)):
  mask=np.array([bool(bits & (1<<i)) for i in range(len(view))])
  want=view[mask]; got=view.take(mask.nonzero()[0])
  assert want.dtype==got.dtype and want.shape==got.shape and want.tobytes()==got.tobytes()
  checks+=1
print(json.dumps(dict(numpy=np.__version__,python=platform.python_version(),machine=platform.machine(),system=platform.system(),exact_payload_cases=checks,rows=rows),indent=2))
