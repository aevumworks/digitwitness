"""Replay finite mixed-key merges and independently check source pairs."""
import json
from collections import Counter
from fractions import Fraction

import numpy as np
import pandas as pd

from mixed_numeric_join import exact_key, review


def expected(a,b,how):
    out=[]
    for i,x in enumerate(a):
        matches=[j for j,y in enumerate(b) if Fraction(int(x))==Fraction(float(y))]
        out.extend((i,j) for j in matches)
        if not matches and how=="left":
            out.append((i,None))
    return Counter(out)


def run(a,b,how,exact):
    l=pd.DataFrame({"k":np.array(a,dtype="int64"),"li":range(len(a))})
    r=pd.DataFrame({"k":np.array(b,dtype="float64"),"ri":range(len(b))})
    if exact:
        l["k"]=[exact_key(int(x),"int") for x in a]
        r["k"]=[exact_key(float(x).hex(),"float") for x in b]
    x=l.merge(r,on="k",how=how)
    return Counter((int(i),None if pd.isna(j) else int(j)) for i,j in zip(x.li,x.ri))


def receipt(a,b,how,observed):
    plan=dict(left=[dict(id=str(i),key=int(x)) for i,x in enumerate(a)],
              right=[dict(id=str(j),key=float(y).hex()) for j,y in enumerate(b)],how=how)
    return review(plan,[[str(i),None if j is None else str(j)]
                        for i,j in observed.elements()])


def main():
    results=[]
    for base in [2**20,2**52,2**53,2**54,2**60,2**62]:
        for sign in [-1,1]:
            a=[sign*(base+x) for x in (-4,-2,-1,0,1,2,4)]
            rosters=([float(sign*base)],[float(sign*base),float(sign*(base+4))],
                     [float(sign*(base-4)),float(sign*base),float(sign*base)])
            for b in rosters:
                for how in ("inner","left"):
                    target=expected(a,b,how)
                    native=run(a,b,how,False)
                    control=run(a,b,how,True)
                    if control!=target:
                        raise ValueError("exact key control failed")
                    native_receipt=receipt(a,b,how,native)
                    if native_receipt["accepted"]!=(native==target) or not receipt(a,b,how,control)["accepted"]:
                        raise ValueError("pair receipt failed")
                    results.append(dict(base=base,sign=sign,how=how,rhs=len(b),
                                        accepted=native==target,missing=sum((target-native).values()),
                                        extra=sum((native-target).values()),controls_pass=control==target))
    print(json.dumps(dict(pandas=pd.__version__,numpy=np.__version__,calls=len(results),
                          native_mismatches=sum(not r["accepted"] for r in results),
                          extra=sum(r["extra"] for r in results),missing=sum(r["missing"] for r in results),
                          control_pass=sum(r["controls_pass"] for r in results),results=results),indent=2))


if __name__=="__main__":
    main()
