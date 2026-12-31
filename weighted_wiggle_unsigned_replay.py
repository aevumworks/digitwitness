"""Compare integer reciprocal and unsigned delta loss as separate factors."""
from collections import defaultdict
import json,random
import numpy as np
import matplotlib
matplotlib.use("Agg")
from matplotlib import pyplot as plt
from weighted_wiggle_receipt import expected,review
from weighted_wiggle_replay import actual_bounds

def adjusted(y,float_ratio,signed_delta):
    # Isolate two numeric choices in a local algebraic reconstruction.
    # The source data are bounded nonnegative integers, exactly representable
    # by float64; using signed changes here does not apply to arbitrary uint64.
    n,m=y.shape
    total=np.sum(y,axis=0)
    reciprocal=np.zeros(m,dtype=np.float64 if float_ratio else total.dtype)
    mask=total>0
    reciprocal[mask]=1/total[mask]
    values=y.astype(np.float64)
    delta=np.diff(values if signed_delta else y,axis=1)
    center=0.0
    bounds=np.empty((n,m,2),dtype=np.float64)
    for j in range(m):
        mass=float(total[j])
        if j:
            above=mass
            for i in range(n):
                above-=values[i,j]
                weight=(above+values[i,j]/2)*float(reciprocal[j])
                center+=(weight-.5)*float(delta[i,j-1])
        bottom=center-mass/2
        for i in range(n):
            top=bottom+values[i,j];bounds[i,j,:]=(bottom,top);bottom=top
    return bounds

def draw_adjusted(ax,bounds):
    x=list(range(bounds.shape[1]))
    return [ax.fill_between(x,row[:,0],row[:,1]) for row in bounds]

def run():
    rng=random.Random(510)
    cases=[[[1,3,2,4],[2,1,3,1]],[[2,2,2],[0,0,0]],[[0,1,0],[0,0,0]],
           [[0,0,0],[0,0,0]],[[1,2,3],[2,3,4]],[[4,3,2],[3,2,1]]]
    for n in (2,3,5):
        for _ in range(4):
            cases.append([[rng.randrange(0,15) for _ in range(5)] for _ in range(n)])
    counts=defaultdict(lambda:dict(charts=0,wrong=0,thickness_wrong=0,changed_bands=0))
    selected=[]
    for case,rows in enumerate(cases):
        plan={"columns":[str(j) for j in range(len(rows[0]))],"layers":[{"id":str(i),"values":row} for i,row in enumerate(rows)],"absolute_tolerance":"0.000000001"}
        for dtype in ("uint8","uint32","uint64"):
            y=np.array(rows,dtype=dtype)
            for mode in ("native","inverse-only","signed-delta-only","both-factors","native-float"):
                fig,ax=plt.subplots()
                if mode=="native":cs=ax.stackplot(list(range(y.shape[1])),y,baseline="weighted_wiggle")
                elif mode=="native-float":cs=ax.stackplot(list(range(y.shape[1])),y.astype(np.float64),baseline="weighted_wiggle")
                else:cs=draw_adjusted(ax,adjusted(y,mode in ("inverse-only","both-factors"),mode in ("signed-delta-only","both-factors")))
                got=actual_bounds(cs,y.shape[1]);plt.close(fig)
                observed=[{"layer":str(i),"column":str(j),"lower_hex":a.hex(),"upper_hex":b.hex()} for i,row in enumerate(got) for j,(a,b) in enumerate(row)]
                receipt=review(plan,observed)
                c=counts[dtype+"/"+mode];c["charts"]+=1;c["wrong"]+=not receipt["matched"];c["thickness_wrong"]+=bool(receipt["wrong_thickness_bands"]);c["changed_bands"]+=len(receipt["changed_bands"])
                if case==0 and dtype=="uint64":
                    selected.append({"mode":mode,"matched":receipt["matched"],"wrong_thickness":len(receipt["wrong_thickness_bands"]),"changed_bands":len(receipt["changed_bands"])})
    return {"matplotlib":matplotlib.__version__,"counts":dict(counts),"selected":selected}
if __name__=="__main__":print(json.dumps(run(),sort_keys=True,indent=2))
