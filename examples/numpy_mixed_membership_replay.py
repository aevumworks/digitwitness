"""Independent numeric equality checks for actual NumPy mixed-dtype membership."""
import json
import numpy as np
from mixed_membership_receipt import SCHEMA, expected, review, sha


def raw(obj):
    return json.dumps(obj, sort_keys=True).encode()


def replay():
    base=1_700_000_000_000_000_000
    cases=[
        ("reported_no_match",[base,base+1],[float(base)+4096*i for i in range(1,33)]),
        ("one_exact_match",[base,base+1],[float(base)]),
        ("small_exact",[-3,-1,0,1,2,3],[-3.,0.,2.5,3.]),
        ("boundary_53",[2**53-1,2**53,2**53+1,-2**53,-2**53-1],[float(2**53),-float(2**53)]),
        ("signed_endpoints",[-2**63,-2**63+1,2**63-1],[float(-2**63),float(2**63)]),
        ("nonfinite_fraction",[-1,0,1],[float("nan"),float("inf"),-float("inf"),-0.,0.5]),
        ("duplicates_and_order",[base+1,base,base+1,base],[float(base)]*33),
        ("empty_lookup",[base,base+1],[]),
    ]
    results=[]
    for name,ints,floats in cases:
        a=raw({"schema":SCHEMA,"integers":[str(i) for i in ints],"binary64":[f.hex() for f in floats]})
        pin=sha(a)
        oracle=[any(i==f for f in floats) for i in ints]
        assert expected(a)==oracle
        for kind in (None,"sort"):
            mask=np.isin(np.array(ints,dtype=np.int64),np.array(floats,dtype=np.float64),kind=kind).tolist()
            b=raw({"schema":SCHEMA,"source_sha256":pin,"mask":mask})
            r=review(a,b,pin)
            results.append({"case":name,"kind":kind or "auto","expected":oracle,"actual":mask,
                "false_positive_ordinals":r["false_positive_ordinals"],"false_negative_ordinals":r["false_negative_ordinals"]})
        # An exact reference built from approved typed data, not producer values.
        assert review(a,raw({"schema":SCHEMA,"source_sha256":pin,"mask":oracle}),pin)["matched"]
    assert results[0]["false_positive_ordinals"]==[0] and results[1]["false_positive_ordinals"]==[0]
    return {"numpy":np.__version__,"cases":results,"disagreements":sum(x["actual"]!=x["expected"] for x in results)}


if __name__ == "__main__":
    print(json.dumps(replay(),sort_keys=True,indent=2))
