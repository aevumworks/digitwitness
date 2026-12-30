"""Exact population excess kurtosis receipt for bounded little-endian signed int64 streams."""
import argparse,hashlib,json,math,re,struct
from fractions import Fraction
from pathlib import Path
MAX_ROWS=16_000_000
def moments(stream):
    digest=hashlib.sha256()
    n=s1=s2=s3=s4=0
    carry=b""
    while True:
        block=stream.read(1024*1024)
        if not block:break
        digest.update(block)
        buf=carry+block;end=len(buf)//8*8
        n+=end//8
        if n>MAX_ROWS:raise ValueError("row budget")
        for (x,) in struct.iter_unpack("<q",buf[:end]):
            xx=x*x;s1+=x;s2+=xx;s3+=xx*x;s4+=xx*xx
        carry=buf[end:]
    if carry or n<2:raise ValueError("complete int64 values required")
    return n,s1,s2,s3,s4,digest.hexdigest()
def exact_population_excess(n,s1,s2,s3,s4):
    var=n*s2-s1*s1
    if n<2 or var<=0:raise ValueError("nonzero variance required")
    fourth=n**3*s4-4*n*n*s1*s3+6*n*s1*s1*s2-3*s1**4
    if fourth<var*var:raise ValueError("inconsistent moments")
    return Fraction(fourth,var*var)-3
def review(stream,pin,observed_hex,tolerance="1e-10"):
    if type(pin) is not str or not re.fullmatch(r"[0-9a-f]{64}",pin):raise ValueError("approved digest")
    if type(tolerance) is not str or not re.fullmatch(r"(?:0|[0-9]{1,3})(?:\.[0-9]{1,16})?(?:e-[0-9]{1,2})?",tolerance):raise ValueError("explicit decimal tolerance")
    tol=Fraction(tolerance)
    if not 0<=tol<=Fraction(1,1000):raise ValueError("tolerance limit")
    if type(observed_hex) is not str or len(observed_hex)>32:raise ValueError("observed binary64 hex")
    observed=float.fromhex(observed_hex)
    if observed.hex()!=observed_hex:raise ValueError("canonical binary64 hex")
    n,a,b,c,d,digest=moments(stream)
    if digest!=pin:raise ValueError("approved source changed")
    expected=exact_population_excess(n,a,b,c,d)
    finite=math.isfinite(observed)
    match=finite and abs(Fraction(observed)-expected)<=tol
    return {"matched":match,"finite_observed":finite,"source_sha256":digest,"rows":n,
            "scope":"exact signed int64 little-endian, population excess kurtosis (biased, no nulls), absolute tolerance",
            "absolute_tolerance":str(tol),"observed_at_least_minus_two":finite and observed>=-2}
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("source",type=Path);p.add_argument("--require-source-sha256",required=True);p.add_argument("--observed-hex",required=True);p.add_argument("--absolute-tolerance",default="1e-10")
    a=p.parse_args()
    try:
        with a.source.open("rb") as f:r=review(f,a.require_source_sha256,a.observed_hex,a.absolute_tolerance)
    except (OSError,ValueError,OverflowError,TypeError):p.exit(2,"kurtosis evidence unavailable\n")
    print(json.dumps(r,sort_keys=True));return int(not r["matched"])
if __name__=="__main__":raise SystemExit(main())
