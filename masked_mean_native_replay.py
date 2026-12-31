"""Native Dask masked averages and exact included-count/merge acceptance."""
import itertools
import json
import hashlib
import sys
from masked_mean_receipt import review

def run():
    import dask,dask.array as da,numpy as np
    values=([2,4,8,16],[30,40,50,60])
    masks=([False,False,False,False],[True,False,True,False],[True,True,True,False])
    rows=[]
    for i,j,chunk,explicit in itertools.product(range(3),range(3),(1,2),(False,True)):
        chosen=[masks[i],masks[j]]
        groups=[{"id":str(k),"values":v,"excluded":m} for k,(v,m) in enumerate(zip(values,chosen))]
        with dask.config.set(scheduler="synchronous"):
            observed=[]
            for g in groups:
                x=da.from_array(np.ma.masked_array(g["values"],mask=g["excluded"],dtype=float),chunks=chunk)
                kwargs={"weights":da.ones(x.shape,chunks=x.chunks)} if explicit else {}
                avg,weight=dask.compute(*da.ma.average(x,returned=True,**kwargs))
                assert float(weight).is_integer()
                observed.append({"id":g["id"],"mean":str(float(avg)),"count":int(weight)})
        result=review(groups,observed)
        assert not result["wrong_mean_ids"]
        if explicit:assert result["match"] and result["combined_match"]
        rows.append(dict(masks=[i,j],chunks=chunk,explicit_weights=explicit,observed=observed,**result))
    return dict(dask=dask.__version__,numpy=np.__version__,rows=rows)
def summary(r):
    rows=r["rows"]
    return dict(dask=r["dask"],numpy=r["numpy"],cases=len(rows),
                denominator_failures=sum(bool(x["wrong_count_ids"]) for x in rows),
                combined_failures=sum(not x["combined_match"] for x in rows),
                rows_sha256=hashlib.sha256(json.dumps(rows,sort_keys=True,separators=(",",":")).encode()).hexdigest())
if __name__=="__main__":
    r=run();print(json.dumps(summary(r) if "--summary" in sys.argv else r,sort_keys=True,indent=2))
