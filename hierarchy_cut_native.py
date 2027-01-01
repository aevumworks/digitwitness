"""Native Ward tree and label results, with a local subtree cut contract."""
import json,random
import numpy as np
import sklearn
from sklearn.cluster import AgglomerativeClustering
from hierarchy_cut_receipt import review

def fixtures():
    for seed in range(24):
        rng=random.Random(9021+seed)
        n=5+seed%5
        x=[[rng.randrange(-5,6),rng.randrange(-5,6)] for _ in range(n)]
        yield f"chain-{seed}",x,True
        yield f"unconstrained-{seed}",x,False
    for middle in [1,2,4,8]:
        yield f"three-point-{middle}",[[0],[middle],[0]],True

def replay(capture_example=False):
    rows=[]; example=None
    for name,x,connected in fixtures():
        n=len(x);conn=None
        if connected:
            conn=np.eye(n,k=1,dtype=int)+np.eye(n,k=-1,dtype=int)
        for threshold in [0.5,1.0,2.0,4.0,8.0]:
            model=AgglomerativeClustering(n_clusters=None,distance_threshold=threshold,connectivity=conn,linkage="ward").fit(x)
            data={"n":n,"children":model.children_.tolist(),"distances":model.distances_.tolist(),"threshold":threshold,"labels":model.labels_.tolist()}
            r=review(**data)
            rows.append({"fixture":name,"threshold":threshold,"matches":r["matches"],"expected_count":r["expected_count"],"observed_count":r["observed_count"]})
            if not r["matches"] and example is None:example=data
    return example if capture_example else {"sklearn":sklearn.__version__,"rows":rows}
if __name__=="__main__":
    import sys
    print(json.dumps(replay("--example" in sys.argv),indent=2))
