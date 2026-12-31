"""Native SciPy distance and predecessor witnesses on the same graph layouts."""
import json
import hashlib
import sys
from shortest_path_replay import graphs
from predecessor_witness import review

def run():
    import numpy as np
    import scipy
    from scipy.sparse.csgraph import shortest_path
    rows=[]
    source=[*graphs(),[[0,1,1,0],[0,0,0,1],[0,0,0,1],[0,0,0,0]]]
    for k,graph in enumerate(source):
        a=np.array(graph,dtype=np.float64);f=np.asfortranarray(a)
        v=np.zeros((len(a)*2,len(a)*2));v[::2,::2]=a
        for layout,data in (("C",a),("F",f),("stride",v[::2,::2]),("F-to-C",np.ascontiguousarray(f))):
            for method in ("auto","FW","D"):
                errors=[];old=sys.unraisablehook
                try:
                    sys.unraisablehook=lambda event:errors.append(type(event.exc_value).__name__)
                    dist,pred=shortest_path(data,method=method,directed=True,overwrite=False,return_predecessors=True)
                finally:sys.unraisablehook=old
                assert np.array_equal(data,a)
                assert all(np.isposinf(x) or (np.isfinite(x) and int(x)==x) for x in dist.flat)
                assert np.issubdtype(pred.dtype,np.integer)
                d=[[None if np.isposinf(x) else int(x) for x in row] for row in dist]
                p=[[None if x==-9999 else int(x) for x in row] for row in pred]
                r=review(graph,{"distances":d,"predecessors":p})
                if layout!="F" or method=="D":assert r["match"],(layout,method,k,r)
                rows.append(dict(graph=k,layout=layout,method=method,errors=errors,**r))
    return {"scipy":scipy.__version__,"numpy":np.__version__,"rows":rows}
def summary(report):
    rows=report["rows"]
    return {"scipy":report["scipy"],"numpy":report["numpy"],"cases":len(rows),
            "distance_failures":sum(not r["distance_match"] for r in rows),
            "predecessor_failures":sum(not r["predecessor_match"] for r in rows),
            "rows_sha256":hashlib.sha256(json.dumps(rows,sort_keys=True,separators=(",",":")).encode()).hexdigest()}
if __name__=="__main__":
    r=run();print(json.dumps(summary(r) if "--summary" in sys.argv else r,sort_keys=True,indent=2))
