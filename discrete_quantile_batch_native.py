"""Local NumPy inverted-CDF calibration on exactly representable fractions only."""
import random,json
import numpy as np
from discrete_quantile_receipt import review_batch

def run():
    rng=random.Random(421)
    families=[[],[None,None],[1],[None,1,1,3,4],
              [2**60,2**60+1,2**60+2,-2**60,None],
              [rng.randrange(-10000,10000) for _ in range(257)]]
    qs=[dict(id=f"{order}:{q}",fraction=q,order=order) for order in ("asc","desc")
        for q in ("0","0.125","0.25","0.375","0.5","0.625","0.75","0.875","1")]
    matched=0
    for vals in families:
        a=np.asarray([v for v in vals if v is not None],dtype=np.int64)
        observed={}
        for q in qs:
            sign=1 if q["order"]=="asc" else -1
            # These invented values omit the unnegatable int64 minimum.
            got=None if len(a)==0 else sign*int(np.quantile(sign*a,float(q["fraction"]),method="inverted_cdf"))
            observed[q["id"]]=dict(status="ok",value=got)
        receipt=review_batch(dict(values=vals,queries=qs),observed)
        assert receipt["matched"],receipt
        matched+=len(qs)
    return dict(numpy=np.__version__,families=len(families),queries=matched,matched=matched)
if __name__=="__main__":print(json.dumps(run(),sort_keys=True))
