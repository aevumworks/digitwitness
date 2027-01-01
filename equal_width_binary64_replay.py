"""Native histogram/interval comparison without claiming the same endpoint policies."""
from collections import Counter
from fractions import Fraction
import json
import math
import warnings
import numpy as np
import pandas as pd
from equal_width_binary64 import assign

MAX=float.fromhex('0x1.fffffffffffffp+1023')
CASES={
    "ordinary":[0.0,0.25,0.5,0.75,1.0],
    "wide":[-1e308,-5e307,0.0,5e307,1e308],
    "maxwide":[-MAX,-1.0,0.0,1.0,MAX],
    "nearmax":[math.nextafter(MAX,0.0),MAX],
    "negative_nearmax":[-MAX,math.nextafter(-MAX,0.0)],
    "nextunit":[1.0,math.nextafter(1.0,2.0)],
    "subnormal":[-math.ulp(0.0),0.0,math.ulp(0.0)],
    "tiny":[1e-300,2e-300,3e-300],
    "constant":[MAX,MAX],
}


def independent(vals,n):
    lo,hi=map(Fraction.from_float,(min(vals),max(vals)))
    if lo==hi:
        return None
    labels=[]
    for v in vals:
        ratio=(Fraction.from_float(v)-lo)*n/(hi-lo)
        labels.append(min(n-1,ratio.numerator//ratio.denominator))
    return labels


def run():
    rows=[]
    for name,values in CASES.items():
        for n in (2,3,4,16):
            want=independent(values,n)
            try:
                actual=assign(values,n)
            except ValueError:
                actual=None
            if actual!=want:
                raise RuntimeError("independent rational labels differ")
            exact_counts=None if actual is None else [Counter(actual)[i] for i in range(n)]
            data=np.array(values,dtype="float64")
            p=dict(status="error",error=None,labels=None,assigned=None)
            h=dict(status="error",error=None,counts=None,covered=None,counts_match_exact=None)
            with warnings.catch_warnings():
                warnings.simplefilter("ignore",RuntimeWarning)
                try:
                    raw=pd.cut(data,n,labels=False)
                    labels=[None if pd.isna(v) else int(v) for v in raw]
                    p.update(status="returned",labels=labels,assigned=sum(v is not None for v in labels))
                except (ValueError,OverflowError,IndexError) as e:
                    p["error"]=type(e).__name__
                try:
                    counts=np.histogram(data,n)[0].tolist()
                    h.update(status="returned",counts=counts,covered=sum(counts),
                             counts_match_exact=None if exact_counts is None else counts==exact_counts)
                except (ValueError,OverflowError,IndexError) as e:
                    h["error"]=type(e).__name__
            rows.append(dict(case=name,bins=n,values=[x.hex() for x in values],exact=actual,
                            exact_counts=exact_counts,pandas=p,numpy=h))
    return dict(pandas=pd.__version__,numpy=np.__version__,rows=rows)


if __name__=="__main__":
    print(json.dumps(run(),indent=2,sort_keys=True))
