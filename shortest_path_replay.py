"""Actual native SciPy layout experiments, independent integer oracle."""
import json
import random
import sys
from shortest_path_receipt import review

def graphs():
    yield [[0,1,5],[0,0,1],[1,0,0]]
    for seed in range(1,12):
        r=random.Random(seed);n=3+seed%5
        yield [[0 if i==j or r.randrange(3)==0 else r.randrange(1,10) for j in range(n)] for i in range(n)]

def replay():
    import numpy as np
    import scipy
    from scipy.sparse.csgraph import shortest_path
    rows=[]
    for index,graph in enumerate(graphs()):
        a=np.array(graph,dtype=np.float64)
        f=np.asfortranarray(a)
        storage=np.zeros((a.shape[0]*2,a.shape[1]*2));storage[::2,::2]=a
        s=storage[::2,::2]
        for layout,data in (("C",a),("F",f),("stride",s),("F-to-C",np.ascontiguousarray(f))):
            assert np.array_equal(data,a)
            for method in ("auto","FW","D"):
                errors=[];old=sys.unraisablehook
                try:
                    sys.unraisablehook=lambda event:errors.append(type(event.exc_value).__name__)
                    result=shortest_path(data,directed=True,method=method,overwrite=False)
                finally:sys.unraisablehook=old
                assert np.array_equal(data,a)
                assert all(np.isinf(v) and v>0 or np.isfinite(v) and int(v)==v for v in result.flat)
                output=[[None if np.isinf(v) else int(v) for v in row] for row in result]
                verdict=review(graph,output)
                rows.append({"graph_id":index,"layout":layout,"method":method,"output":output,
                             "unraisable_error_types":errors,"different_count":verdict["different_count"]})
    return {"numpy":np.__version__,"scipy":scipy.__version__,"graphs":list(graphs()),"cases":rows}

if __name__=="__main__":
    print(json.dumps(replay(),sort_keys=True,separators=(",",":")))
