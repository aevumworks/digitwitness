"""Verify exact string tensor shape, scalar type and row-major text values."""
import argparse
import hashlib
import json
import math
from pathlib import Path
MAX_BYTES=8*1024*1024
MAX_VALUES=250_000


def _tensor(value,*,expected):
    if not isinstance(value,dict) or set(value)!={"shape","values"}:
        raise ValueError("explicit tensor shape and flat values required")
    shape,values=value["shape"],value["values"]
    if not isinstance(shape,list) or len(shape)>8 or any(type(n) is not int or not 0<=n<=MAX_VALUES for n in shape):
        raise ValueError("bounded tensor shape required")
    count=math.prod(shape)
    if count>MAX_VALUES or not isinstance(values,list) or len(values)!=count:
        raise ValueError("shape and flat value count differ or over budget")
    total=0
    for v in values:
        if type(v) is str:
            total+=len(v.encode("utf-8"))
            if total>MAX_BYTES:raise ValueError("text exceeds byte budget")
        elif expected or type(v) not in (int,float,bool,type(None)):
            raise ValueError("unexpected tensor scalar type")
    return shape,values


def review(expected,actual):
    es,ev=_tensor(expected,expected=True);shape,values=_tensor(actual,expected=False)
    same_shape=es==shape
    wrong_type=sum(type(v) is not str for v in values)
    wrong=None;positions=[]
    if same_shape:
        wrong=0
        for i,(a,b) in enumerate(zip(ev,values)):
            if type(b) is not str or a!=b:
                wrong+=1
                if len(positions)<32:positions.append(i)
    return {"matched":same_shape and wrong==0,"shape_matches":same_shape,
            "expected_elements":len(ev),"observed_elements":len(values),
            "non_string_elements":wrong_type,"different_elements":wrong,
            "first_different_flat_positions":positions}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("expected",type=Path);p.add_argument("observed",type=Path);p.add_argument("--expected-sha256",required=True)
    a=p.parse_args()
    def load(path):
        with path.open("rb") as f:raw=f.read(MAX_BYTES+1)
        if len(raw)>MAX_BYTES:raise ValueError("JSON exceeds budget")
        def unique(pairs):
            obj={}
            for k,v in pairs:
                if k in obj:raise ValueError("duplicate JSON key")
                obj[k]=v
            return obj
        return raw,json.loads(raw.decode("utf-8"),object_pairs_hook=unique)
    try:
        raw,expected=load(a.expected)
        if hashlib.sha256(raw).hexdigest()!=a.expected_sha256:raise ValueError("approved expected digest mismatch")
        _,observed=load(a.observed);result=review(expected,observed)
    except (ValueError,OSError,RecursionError) as exc:p.exit(2,f"Cannot verify: {type(exc).__name__}\n")
    print(json.dumps(result,sort_keys=True,indent=2))
    return 0 if result["matched"] else 1
if __name__=="__main__":raise SystemExit(main())
