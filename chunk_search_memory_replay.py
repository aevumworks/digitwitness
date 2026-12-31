"""Before/after bounded receipt memory benchmark, no SDK required."""
import bisect
import itertools
import json
import statistics
import time
import tracemalloc
from chunk_search_receipt import expected,token,MAX_ITEMS


def baseline(plan):
    # Prior allocation strategy, retained for reproducible comparison.
    if type(plan) is not dict or set(plan)!={"chunks","needles","side","null_placement"}:
        raise ValueError("invalid plan")
    chunks,needles,side,place=(plan[k] for k in ("chunks","needles","side","null_placement"))
    if (type(chunks) is not list or not 1<=len(chunks)<=4096 or type(needles) is not list
        or not 1<=len(needles)<=MAX_ITEMS or side not in ("left","right") or place not in ("start","end")):
        raise ValueError("invalid plan")
    values=[]
    for chunk in chunks:
        if type(chunk) is not list or len(chunk)>MAX_ITEMS-len(values):raise ValueError("invalid chunk")
        values.extend(token(x) for x in chunk)
    nonnull=[x for x in values if x is not None]
    if not nonnull or any(a>b for a,b in zip(nonnull,nonnull[1:])):raise ValueError("invalid sorted values")
    nulls=len(values)-len(nonnull)
    offset=nulls if place=="start" else 0
    if values!=([None]*nulls+nonnull if place=="start" else nonnull+[None]*nulls):raise ValueError("invalid null placement")
    f=bisect.bisect_left if side=="left" else bisect.bisect_right
    return [None if token(x) is None else offset+f(nonnull,x) for x in needles],len(values),offset,len(nonnull)


def outcome(func,plan):
    try:return ("ok",func(plan))
    except ValueError:return ("invalid",None)


def corpus():
    groups=0
    for values in itertools.product((None,-1,0,1,False),repeat=4):
        for cuts in range(8):
            edges=[0]+[i for i in range(1,4) if cuts&(1<<(i-1))]+[4]
            parts=[[]]+[list(values[a:b]) for a,b in zip(edges,edges[1:])]+[[]]
            for place,side in itertools.product(("start","end"),("left","right")):
                plan={"chunks":parts,"needles":[-2,-1,0,1,2,None],"side":side,"null_placement":place}
                assert outcome(baseline,plan)==outcome(expected,plan)
                groups+=1
    return groups


def measured(func,plan):
    times=[];peaks=[]
    for _ in range(5):
        start=time.perf_counter();answer=func(plan);times.append(time.perf_counter()-start)
        tracemalloc.start()
        try:
            assert func(plan)==answer
            peaks.append(tracemalloc.get_traced_memory()[1])
        finally:tracemalloc.stop()
    return answer,statistics.median(times),statistics.median(peaks)


def main():
    observations=[]
    for place,side in itertools.product(("start","end"),("left","right")):
        vals=[i//3 for i in range(80000)]
        row=[None]*20000+vals if place=="start" else vals+[None]*20000
        plan={"chunks":[row[i:i+1000] for i in range(0,100000,1000)],"needles":list(range(-1,40000,10))+[None],
              "side":side,"null_placement":place}
        a,t0,m0=measured(baseline,plan);b,t1,m1=measured(expected,plan)
        assert a==b
        observations.append({"placement":place,"side":side,"before_s":t0,"after_s":t1,
                             "before_peak":m0,"after_peak":m1,"equal":True})
    print(json.dumps({"exhaustive_groups":corpus(),"rows":100000,"observations":observations},sort_keys=True))

if __name__=="__main__":main()
