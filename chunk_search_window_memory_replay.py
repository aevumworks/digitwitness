"""Native before/after scratch allocation comparison for source validation."""
import itertools
import json
import statistics
import time
import tracemalloc
import pyarrow as pa
import pyarrow.compute as pc
from chunk_search_receipt import expected
from chunk_search_window import approved_window_search

def baseline(values,plan):
    want,total,offset,count=expected(plan)
    if values.to_pylist()!=[x for chunk in plan["chunks"] for x in chunk]:
        raise ValueError("actual source differs from approved logical values")
    trimmed=values.slice(offset,count)
    local=pc.search_sorted(trimmed,pa.array(plan["needles"],type=pa.int64()),side=plan["side"]).to_pylist()
    adapted=[None if x is None else x+offset for x in local]
    if adapted!=want:raise ValueError("native trimmed search differs from approved insertion indices")
    return trimmed,adapted

def measure(func,a,p):
    result=func(a,p)
    times=[];peaks=[]
    for _ in range(3):
        start=time.perf_counter();b=func(a,p);times.append(time.perf_counter()-start)
        assert b[1]==result[1] and b[0].equals(result[0])
        tracemalloc.start()
        try:
            b=func(a,p)
            peaks.append(tracemalloc.get_traced_memory()[1])
        finally:tracemalloc.stop()
        assert b[1]==result[1] and b[0].equals(result[0])
    return result,statistics.median(times),statistics.median(peaks)

def main():
    result=[]
    for placement,encoding in itertools.product(("start","end"),("plain","run-end")):
        base=[10000+i//3 for i in range(80000)]
        values=[None]*20000+base if placement=="start" else base+[None]*20000
        plan={"chunks":[values[i:i+1000] for i in range(0,len(values),1000)],
              "needles":list(range(0,50000,10))+[None],"side":"right","null_placement":placement}
        parts=[pa.array(values[i:i+5317],type=pa.int64()) for i in range(0,len(values),5317)]
        a=pa.chunked_array([pc.run_end_encode(c) for c in parts] if encoding=="run-end" else parts)
        old,t0,m0=measure(baseline,a,plan)
        new,t1,m1=measure(approved_window_search,a,plan)
        assert old[0].equals(new[0]) and old[1]==new[1]
        result.append({"placement":placement,"encoding":encoding,"before_s":t0,"after_s":t1,
                       "before_peak":m0,"after_peak":m1,"equal":True})
    print(json.dumps({"version":pa.__version__,"rows":100000,"observations":result},sort_keys=True))

if __name__=="__main__":main()
