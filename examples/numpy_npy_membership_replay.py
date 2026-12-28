"""Actual numpy.save arrays, independent stdlib NPY acceptance."""
import io
import json
import numpy as np
from npy_membership_receipt import review
from mixed_membership_receipt import sha


def save(v,version):
    f=io.BytesIO()
    np.lib.format.write_array(f,v,version=(version,0),allow_pickle=False)
    return f.getvalue()


def run():
    base=1_700_000_000_000_000_000
    results=[]
    for ae in "<>":
        for be in "<>":
            for version in (1,2):
                a=np.array([base,base+1,0,-2**63,-2**63+1],dtype=ae+"i8")
                b=np.array([float(base),-0.,float(-2**63)],dtype=be+"f8")
                ar,br=save(a,version),save(b,version)
                actual=save(np.isin(a,b,kind="sort"),version)
                expected=save(np.array([any(int(x)==float(y) for y in b) for x in a],dtype=bool),version)
                r=review(ar,br,actual,sha(ar),sha(br))
                g=review(ar,br,expected,sha(ar),sha(br))
                results.append({"integer_endian":ae,"float_endian":be,"version":version,
                    "actual_matched":r["matched"],"reference_matched":g["matched"],
                    "false_positive_ordinals":r["false_positive_ordinals"]})
                assert r["false_positive_ordinals"]==[1,4] and g["matched"]
    return {"numpy":np.__version__,"cases":results}
if __name__=="__main__":print(json.dumps(run(),sort_keys=True,indent=2))
