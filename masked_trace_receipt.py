"""Check a bounded exact zero-filled 2-D integer/complex trace result."""
import argparse,hashlib,json,math
from pathlib import Path

LIMIT=1_000_000
DTYPES={"int64","uint64","complex64","complex128"}

def components(x,complex_value,integer=False):
    values=x if complex_value else [x,0]
    if type(values) is not list or len(values)!=2:
        raise ValueError("real/imag pair")
    if integer:
        if any(type(v) is not int for v in values):raise ValueError("integer components required")
    elif any(type(v) not in (int,float) or abs(v)>2**64 or not math.isfinite(v) for v in values):
        raise ValueError("finite numeric components")
    return values

def expected(plan):
    if type(plan) is not dict or set(plan)!={"dtype","matrix","mask","offset"}:
        raise ValueError("plan fields")
    dtype,matrix,mask,offset=(plan[x] for x in ("dtype","matrix","mask","offset"))
    if type(dtype) is not str or dtype not in DTYPES or type(offset) is not int or abs(offset)>4096:
        raise ValueError("unsupported trace intent")
    if type(matrix) is not list or type(mask) is not list or not 1<=len(matrix)<=4096 or len(mask)!=len(matrix):
        raise ValueError("matrix rows")
    if type(matrix[0]) is not list or not 1<=len(matrix[0])<=4096:raise ValueError("matrix columns")
    columns=len(matrix[0])
    if len(matrix)*columns>65536:raise ValueError("matrix budget")
    complex_input=dtype.startswith("complex")
    low=0 if dtype=="uint64" else -(2**63)
    high=2**64-1 if dtype=="uint64" else 2**63-1
    if complex_input:
        high=2**(24 if dtype=="complex64" else 53);low=-high
    sums=[0,0];absolute=[0,0];selected=0
    for i,(row,flags) in enumerate(zip(matrix,mask)):
        if type(row) is not list or type(flags) is not list or len(row)!=columns or len(flags)!=columns or any(type(f) is not bool for f in flags):
            raise ValueError("rectangular values and explicit mask required")
        for j,x in enumerate(row):
            pair=components(x,complex_input,integer=True)
            if any(v<low or v>high for v in pair):raise ValueError("input outside exact scope")
            if j-i==offset and not flags[j]:
                selected+=1
                for k,v in enumerate(pair):sums[k]+=v;absolute[k]+=abs(v)
    # Bound every reduction intermediate; no wraparound/rounding claims.
    if any(v>high for v in absolute):raise ValueError("trace outside exact scope")
    return dtype,sums,selected

def review(plan,observed):
    dtype,sums,selected=expected(plan)
    if type(observed) is not dict or set(observed)!={"dtype","value"} or type(observed["dtype"]) is not str or observed["dtype"] not in DTYPES|{"float32","float64","int32","uint32","int8"}:
        raise ValueError("observed scalar record")
    kind=observed["dtype"]
    actual=components(observed["value"],kind.startswith("complex"),integer=kind.startswith(("int","uint")))
    type_match=kind==dtype
    value_match=all(a==b for a,b in zip(sums,actual))
    return {"matched":type_match and value_match,"dtype_matched":type_match,"value_matched":value_match,
            "expected_dtype":dtype,"expected_value":sums if dtype.startswith("complex") else sums[0],"selected_unmasked":selected}

def unique(pairs):
    obj={}
    for k,v in pairs:
        if k in obj:raise ValueError("duplicate JSON key")
        obj[k]=v
    return obj
def read(p):
    with p.open("rb") as f:raw=f.read(LIMIT+1)
    if len(raw)>LIMIT:raise ValueError("file size")
    return raw
def load(raw):
    return json.loads(raw.decode("utf-8"),object_pairs_hook=unique)
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("plan",type=Path);p.add_argument("observed",type=Path);p.add_argument("--require-plan-sha256",required=True)
    a=p.parse_args()
    try:
        raw=read(a.plan)
        if hashlib.sha256(raw).hexdigest()!=a.require_plan_sha256:raise ValueError("plan pin")
        result=review(load(raw),load(read(a.observed)))
    except (OSError,ValueError,TypeError,OverflowError,RecursionError):
        p.exit(2,"trace evidence unavailable\n")
    print(json.dumps(result,sort_keys=True));return int(not result["matched"])
if __name__=="__main__":raise SystemExit(main())
