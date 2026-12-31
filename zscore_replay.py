"""Native SciPy standardization across scientific units and narrow dynamic ranges."""
import itertools,json,math,warnings
import numpy as np
import scipy
from scipy.stats import zscore
from zscore_receipt import expected,review,scaled_scores

def encoded(values):
    return [float(x).hex() if math.isfinite(x) else None for x in values]

def run():
    families={
        "positive":[1,2,3,5,9,14],
        "signed":[-4,-1,0,2,7,12],
        "symmetric":[-9,-3,3,9,0,0],
        "close":[1+math.ldexp(i,-49) for i in (0,1,2,4,8,16)],
        "mixed":[-1e-12,1e-12,0.0,0.2,1,2],
    }
    counts={};examples=[]
    for (name,base),scale,ddof in itertools.product(families.items(),(1e-300,1e-160,1e-100,1,1e100,1e160,1e300),(0,1,2)):
        a=np.array(base,dtype=np.float64)*scale
        p=dict(values=encoded(a),ddof=ddof)
        ref=expected(p)
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            native=encoded(zscore(a,ddof=ddof))
            normalized=encoded(zscore(a/np.max(np.abs(a)),ddof=ddof))
        stable=encoded(scaled_scores(p))
        for kind,obs in (("native",native),("maxabs_then_native",normalized),("power2_pivot",stable)):
            r=review(p,obs)
            t=counts.setdefault(kind+"/"+name,dict(cases=0,wrong=0,wrong_values=0,nonfinite=0,all_zero=0))
            t["cases"]+=1;t["wrong"]+=not r["matched"];t["wrong_values"]+=len(r["changed_indices"])
            t["nonfinite"]+=len(r["nonfinite_indices"])
            t["all_zero"]+=all(x is not None and float.fromhex(x)==0 for x in obs)
        if name=="positive" and scale==1e160 and ddof==0 or name=="close" and scale==1 and ddof==0:
            examples.append(dict(family=name,plan=p,expected=encoded(ref),native=native,normalized=normalized,stable=stable))
    return dict(scipy=scipy.__version__,numpy=np.__version__,counts=counts,examples=examples)
if __name__=="__main__":print(json.dumps(run(),sort_keys=True,indent=2))
