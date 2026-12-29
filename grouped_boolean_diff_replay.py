"""Native pandas GroupBy.diff on explicit boolean/null source rosters."""
import itertools,json
import pandas as pd
import numpy as np
from grouped_boolean_diff_receipt import review

def token(v):
    if pd.isna(v):return None
    if isinstance(v,(bool,np.bool_)):return bool(v)
    return float(v) if isinstance(v,(int,float,np.number)) else str(v)

def replay():
    counts={}
    for dtype,values in (("bool",(False,True)),("boolean",(False,True,None))):
        for vals in itertools.product(values,repeat=4):
            for groups in (("a","a","b","b"),("a","b","a","b"),("a",)*4):
                rows=[{"id":str(i),"group":g,"value":v} for i,(g,v) in enumerate(zip(groups,vals))]
                series=pd.Series(vals,dtype=dtype,index=[str(i) for i in range(4)])
                keys=pd.Series(groups,index=series.index)
                for lag in (-2,-1,0,1,2):
                    for mode in ("native","xor_shift"):
                        try:
                            if mode=="native":result=series.groupby(keys,sort=False).diff(lag)
                            else:
                                logical=series.astype("boolean")
                                result=logical ^ logical.groupby(keys,sort=False).shift(lag)
                            receipt=review(rows,lag,{str(k):token(v) for k,v in result.items()})
                            state="match" if receipt["matched"] else "mismatch"
                        except (TypeError,ValueError,NotImplementedError):state="error"
                        key="/".join((dtype,mode,state));counts[key]=counts.get(key,0)+1
    return {"pandas":pd.__version__,"numpy":np.__version__,"counts":counts,"total":sum(counts.values())}
if __name__=="__main__":print(json.dumps(replay(),sort_keys=True,indent=2))
