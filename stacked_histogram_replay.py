import itertools,json
from stacked_histogram_receipt import review
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
BINS=[0,1,2,3,4]
GROUPS=[[0.25,0.75,1.25,3.25,4],[0.5,2.25,2.75,2.75],[1.5,1.5,2.5,3.5]]
WEIGHTS=[[0.5,1.5,2,3,1],[1,2,0.5,1.5],[2,1,1.5,0.5]]
BASES={"none":None,"zero":0.0,"positive":2.5,"negative":-2.0,"per_bin":[0.0,1.5,-2.0,3.0]}
def expected(weighted,bottom):
    totals=[0.0]*4;result=[]
    weights=WEIGHTS if weighted else [[1.0]*len(g) for g in GROUPS]
    for group,w in zip(GROUPS,weights):
        counts=[0.0]*4
        for x,v in zip(group,w):
            ix=min(int(x),3);counts[ix]+=v
        layers=[]
        for i,n in enumerate(counts):
            layers.append([bottom[i]+totals[i],n]);totals[i]+=n
        result.append(layers)
    return result
def geometry(containers,orientation):
    return [[[float(p.get_y()),float(p.get_height())] if orientation=="vertical" else [float(p.get_x()),float(p.get_width())] for p in c] for c in containers]
def run():
    cases=[]
    for orient,kind,(label,bottom),weighted in itertools.product(["vertical","horizontal"],["bar","barstacked"],BASES.items(),[False,True]):
        base=[0.0]*4 if bottom is None else [bottom]*4 if isinstance(bottom,float) else list(bottom)
        wanted=expected(weighted,base)
        fig,ax=plt.subplots()
        try:
            c,_,bars=ax.hist(GROUPS,bins=BINS,stacked=True,bottom=bottom,histtype=kind,orientation=orient,weights=WEIGHTS if weighted else None)
            actual=geometry(bars,orient)
            returned=c.tolist()
        finally:plt.close(fig)
        assert returned==[[sum(wanted[g][i][1] for g in range(k+1)) for i in range(4)] for k in range(3)]
        fig,ax=plt.subplots()
        try:
            controls=[]
            for layer in wanted:
                origins,heights=zip(*layer)
                controls.append(ax.bar(BINS[:-1],heights,width=1,bottom=origins,align="edge") if orient=="vertical" else ax.barh(BINS[:-1],heights,height=1,left=origins,align="edge"))
            control=geometry(controls,orient)
        finally:plt.close(fig)
        assert control==wanted
        contract={"bins":[{"id":str(i),"baseline":str(v)} for i,v in enumerate(base)],
                  "layers":[{"id":str(k),"counts":[{"bin":str(i),"count":str(v[1])} for i,v in enumerate(layer)]} for k,layer in enumerate(wanted)],
                  "absolute_tolerance":"0"}
        observed=[{"layer":str(k),"bin":str(i),"origin":str(v[0]),"extent":str(v[1])} for k,layer in enumerate(actual) for i,v in enumerate(layer)]
        checked=review(contract,observed)
        wrong=[[l,i] for l in range(3) for i in range(4) if actual[l][i]!=wanted[l][i]]
        assert checked["changed_patches"]==[[str(l),str(i)] for l,i in wrong]
        cases.append({"orientation":orient,"histtype":kind,"bottom":label,"weighted":weighted,"counts_correct":True,
                      "expected":wanted,"actual":actual,"manual_control_matches":control==wanted,
                      "wrong_patches":wrong,"matched":not wrong,"negative_heights":sum(x[1]<0 for layer in actual for x in layer)})
    return {"matplotlib":matplotlib.__version__,"cases":cases}
if __name__=="__main__":print(json.dumps(run(),sort_keys=True))
