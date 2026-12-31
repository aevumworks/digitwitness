"""Actual bounded NumPy array transformations and full backing-buffer verification."""
from itertools import product
import json
from concat_snapshot_adapter import concatenate_snapshot

def replay():
    import numpy as np
    from concat_snapshot_receipt import review
    checked=0;wrong=0;guards=0;identities=0
    for n,layout,dtype in product((4,8,12),("contiguous","reversed","strided"),("int32","int64","float64")):
        for k,pattern in product((1,n//2,n-1),("prepend","append","rotate-left","rotate-right","reverse","disjoint")):
            backing=np.arange(2*n+6,dtype=dtype)+11
            physical=list(range(2,2+n)) if layout!="strided" else list(range(2,2+2*n,2))
            out=backing[2:2+n] if layout!="strided" else backing[2:2+2*n:2]
            if layout=="reversed":out=out[::-1];physical.reverse()
            new=np.arange(k,dtype=dtype)+100
            a,b={
                "prepend":(new,out[:-k]),"append":(out[k:],new),
                "rotate-left":(out[k:],out[:k]),"rotate-right":(out[-k:],out[:-k]),
                "reverse":(out[::-1],out[:0]),"disjoint":(np.arange(k,dtype=dtype)+200,np.arange(n-k,dtype=dtype)+300)
            }[pattern]
            original=[int(x) for x in backing.tolist()]
            snapshot=[int(x) for x in a.tolist()+b.tolist()]
            plan={"original":original,"write_indices":physical,"segments":[{"literals":snapshot}]}
            result=concatenate_snapshot((a,b),out)
            r=review(plan,[int(x) for x in backing.tolist()])
            checked+=1;wrong+=not r["matched"];guards+=bool(r["changed_untouched_indices"]);identities+=result is not out
    return {"numpy":np.__version__,"calls":checked,"wrong":wrong,"guards_changed":guards,"identity_wrong":identities}
if __name__=="__main__":print(json.dumps(replay(),sort_keys=True))
