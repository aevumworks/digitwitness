"""Local benchmark: compare many single sorts with one exact shared sort."""
import hashlib,json,random,time,statistics
from discrete_quantile_receipt import expected,expected_batch

def run():
    rng=random.Random(9301)
    values=[None if i%19==0 else rng.randrange(-(2**62),2**62) for i in range(100000)]
    queries=[{"id":str(i),"fraction":f"{i%101/100:.2f}","order":"asc" if i%2 else "desc"}
             for i in range(200)]
    plan={"values":values,"queries":queries}
    def single():return {q["id"]:expected({"values":values,"fraction":q["fraction"],"order":q["order"]}) for q in queries}
    times=[[],[]];answer=None
    for trial in range(3):
        for k in (0,1) if trial%2==0 else (1,0):
            t=time.perf_counter();out=(single() if k==0 else expected_batch(plan));times[k].append(time.perf_counter()-t)
            raw=json.dumps(out,sort_keys=True,separators=(",",":")).encode()
            if answer is None:answer=raw
            assert answer==raw
    a,b=map(statistics.median,times)
    return dict(rows=len(values),queries=len(queries),single_seconds=a,batch_seconds=b,
                speedup=a/b,result_sha256=hashlib.sha256(answer).hexdigest())
if __name__=="__main__":print(json.dumps(run(),sort_keys=True))
