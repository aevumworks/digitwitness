"""Measure exact NPY membership with invented arrays, no NumPy install."""
import hashlib,json,tracemalloc
from time import perf_counter
from npy_membership_receipt import review,array
from mixed_membership_receipt import sha,exact_membership
from try_npy_membership import fixture

def replay():
    n=200000;base=2**53
    lookup=[float(base+i*10000) for i in range(20)]
    a=fixture("<i8",range(base,base+n))
    b=fixture(">f8",lookup,2)
    mask=fixture("|b1",[i%10000==0 for i in range(n)])
    def materialized():
        ints=array(a,"integer");floats=array(b,"float");expected=exact_membership(ints,floats);observed=array(mask,"mask")
        return {"matched":expected==observed,"integer_sha256":sha(a),"float_sha256":sha(b),"mask_sha256":sha(mask),
            "rows":len(ints),"lookup_rows":len(floats),"expected_matches":sum(expected),"observed_matches":sum(observed),
            "false_positive_ordinals":[i for i,(x,y) in enumerate(zip(expected,observed)) if not x and y],
            "false_negative_ordinals":[i for i,(x,y) in enumerate(zip(expected,observed)) if x and not y]}
    rows=[];results=[]
    for name,fn in [("materialized",materialized),("streamed",lambda:review(a,b,mask,sha(a),sha(b)))]:
        tracemalloc.start()
        try:
            start=perf_counter();result=fn();elapsed=perf_counter()-start;_,peak=tracemalloc.get_traced_memory()
        finally:tracemalloc.stop()
        rows.append(dict(mode=name,seconds=elapsed,traced_peak_bytes=peak));results.append(result)
    assert results[0]==results[1] and results[1]["expected_matches"]==20 and results[1]["matched"]
    return {"rows":n,"lookup_rows":20,"matched":True,"identical_reports":True,
        "sha256":hashlib.sha256(json.dumps(results[1],sort_keys=True).encode()).hexdigest(),"measurements":rows}
if __name__=="__main__":print(json.dumps(replay(),indent=2))
