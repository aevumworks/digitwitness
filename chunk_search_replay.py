import json,itertools,bisect
from collections import defaultdict
import pyarrow as pa,pyarrow.compute as pc
from chunk_search_receipt import expected as receipt_expected,review

def partitions(values):
    for bits in itertools.product((False,True),repeat=len(values)-1):
        out=[];start=0
        for j,cut in enumerate(bits,1):
            if cut:out.append(values[start:j]);start=j
        out.append(values[start:]);yield out

def expected(values,needle,side,place):
    if needle is None:return None
    non_null=[x for x in values if x is not None]
    offset=len(values)-len(non_null) if place=="start" else 0
    return offset+(bisect.bisect_left if side=="left" else bisect.bisect_right)(non_null,needle)

def run():
    counts=defaultdict(lambda:dict(calls=0,needles=0,wrong_calls=0,wrong_needles=0,null_wrong=0))
    examples=[]
    nums=[[-2,0,0,4],[-3],[2,2],[-4,-1,7,9],[0,0,0],[1,3,5,7,9]]
    for base,n_null,place in itertools.product(nums,range(4),("start","end")):
        if n_null==0 and place=="start":continue
        values=[None]*n_null+base if place=="start" else base+[None]*n_null
        needles=[min(base)-1,*sorted(set(base)),max(base)+1,None]
        needles=sorted(set(v for v in needles if v is not None))+[None]
        qa=pa.array(needles,type=pa.int64())
        for parts in partitions(values):
            for encoding,side in itertools.product(("plain","run-end"),("left","right")):
                want=[expected(values,v,side,place) for v in needles]
                chunks=[pa.array(p,type=pa.int64()) for p in parts]
                if encoding=="run-end":chunks=[pc.run_end_encode(a) for a in chunks]
                a=pa.chunked_array(chunks)
                got=pc.search_sorted(a,qa,side=side).to_pylist()
                plan={"chunks":parts,"needles":needles,"side":side,"null_placement":place}
                if receipt_expected(plan)[0]!=want or review(plan,got)["matched"]!=(got==want):raise ValueError("chunk receipt mismatch")
                key=encoding+"/chunked/"+("no-null" if n_null==0 else place)
                r=counts[key];r["calls"]+=1;r["needles"]+=len(needles);r["wrong_calls"]+=got!=want;r["wrong_needles"]+=sum(x!=y for x,y in zip(got,want));r["null_wrong"]+=got[-1] is not None
                if got!=want and len(examples)<10:examples.append({"chunks":parts,"needles":needles,"side":side,"null_placement":place,"encoding":encoding,"expected":want,"actual":got})
        for encoding,side in itertools.product(("plain","run-end"),("left","right")):
            a=pa.array(values,type=pa.int64())
            if encoding=="run-end":a=pc.run_end_encode(a)
            got=pc.search_sorted(a,qa,side=side).to_pylist()
            want=[expected(values,v,side,place) for v in needles]
            plan={"chunks":[values],"needles":needles,"side":side,"null_placement":place}
            if receipt_expected(plan)[0]!=want or review(plan,got)["matched"]!=(got==want):raise ValueError("single receipt mismatch")
            key=encoding+"/single/"+("no-null" if n_null==0 else place)
            r=counts[key];r["calls"]+=1;r["needles"]+=len(needles);r["wrong_calls"]+=got!=want;r["wrong_needles"]+=sum(x!=y for x,y in zip(got,want));r["null_wrong"]+=got[-1] is not None
    return {"pyarrow":pa.__version__,"counts":dict(counts),"examples":examples}
if __name__=="__main__":print(json.dumps(run(),sort_keys=True,indent=2))
