"""Compare ordered, one-level Arrow list captures against pinned integer input."""
import argparse,hashlib,json,math,re
from fractions import Fraction
from pathlib import Path

LIMIT=2*1024*1024

def decode(data):
    if not isinstance(data,bytes) or not 0<len(data)<=LIMIT:
        raise ValueError("bounded capture required")
    d=json.loads(data)
    if not isinstance(d,dict) or set(d)!={"container","size","value_type","rows"}:
        raise ValueError("capture shape")
    c,s,t,rows=(d[k] for k in ("container","size","value_type","rows"))
    if c not in ("list","large_list","fixed_size_list") or t not in ("int64","uint64","float64"):
        raise ValueError("unsupported list type")
    if c=="fixed_size_list":
        if type(s) is not int or not 1<=s<=100000:raise ValueError("fixed size")
    elif s is not None:raise ValueError("unexpected fixed size")
    if not isinstance(rows,list) or len(rows)>100000:raise ValueError("row roster")
    values=[];count=0
    for row in rows:
        if row is None:
            values.append(None);continue
        if not isinstance(row,list) or (s is not None and len(row)!=s):
            raise ValueError("list shape")
        count+=len(row)
        if count>100000:raise ValueError("leaf count")
        cells=[]
        for v in row:
            if v is None:cells.append(None);continue
            if not isinstance(v,str) or len(v)>32:raise ValueError("exact scalar string")
            if t=="float64":
                f=float.fromhex(v)
                if not math.isfinite(f) or f.hex()!=v:raise ValueError("finite canonical float")
                cells.append(Fraction.from_float(f))
            else:
                if not re.fullmatch(r"-?(0|[1-9][0-9]*)",v):raise ValueError("integer string")
                i=int(v)
                low,high=(-(2**63),2**63-1) if t=="int64" else (0,2**64-1)
                if not low<=i<=high or str(i)!=v:raise ValueError("integer range")
                cells.append(Fraction(i))
        values.append(cells)
    return (c,s,t),values

def review(approved,observed,pin):
    if not isinstance(pin,str) or hashlib.sha256(approved).hexdigest()!=pin:
        raise ValueError("approved capture hash mismatch")
    a,x=decode(approved);b,y=decode(observed)
    if a[2] not in ("int64","uint64"):raise ValueError("approved integer list required")
    def topology(rows):
        return [None if row is None else [v is None for v in row] for row in rows]
    shape=topology(x)==topology(y)
    exact=x==y
    schema=a==b
    differences=sum(i!=j for i,j in zip(x,y))+abs(len(x)-len(y))
    return {"matched":schema and exact,"schema_matches":schema,"null_topology_matches":shape,
            "numeric_rows_match":exact,"different_rows":differences,
            "approved_rows":len(x),"observed_rows":len(y),"approved_sha256":pin,
            "observed_sha256":hashlib.sha256(observed).hexdigest()}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("approved",type=Path);p.add_argument("observed",type=Path)
    p.add_argument("--require-approved-sha256",required=True);a=p.parse_args()
    def read(path):
        with path.open("rb") as f:return f.read(LIMIT+1)
    try:r=review(read(a.approved),read(a.observed),a.require_approved_sha256)
    except (OSError,ValueError,TypeError,OverflowError,RecursionError):p.exit(2,"nested integer evidence unavailable\n")
    print(json.dumps(r,sort_keys=True));return int(not r["matched"])
if __name__=="__main__":raise SystemExit(main())
