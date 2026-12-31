import itertools,json
from stacked_histogram_receipt import review
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from stacked_histogram_fixture import BINS,GROUPS,WEIGHTS,BASES,expected,contract,observations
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
        checked=review(contract(weighted,label),observations(actual))
        wrong=[[l,i] for l in range(3) for i in range(4) if actual[l][i]!=wanted[l][i]]
        assert checked["changed_patches"]==[[str(l),str(i)] for l,i in wrong]
        cases.append({"orientation":orient,"histtype":kind,"bottom":label,"weighted":weighted,"counts_correct":True,
                      "expected":wanted,"actual":actual,"manual_control_matches":control==wanted,
                      "wrong_patches":wrong,"matched":not wrong,"negative_heights":sum(x[1]<0 for layer in actual for x in layer)})
    return {"matplotlib":matplotlib.__version__,"cases":cases}
if __name__=="__main__":print(json.dumps(run(),sort_keys=True))
