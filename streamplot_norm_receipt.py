"""Verify explicitly approved color normalization bounds for finite scalar fields."""
import math
def expected_bounds(values,*,mode="linear",vmin=None,vmax=None):
    if mode not in ("linear","log"):raise ValueError("unsupported norm")
    values=list(values)
    if not values or any(type(v) not in (int,float) or not math.isfinite(v) or (mode=="log" and v<=0) for v in values):
        raise ValueError("finite values required; positive for log")
    a=min(values) if vmin is None else vmin
    b=max(values) if vmax is None else vmax
    if any(type(v) not in (int,float) or not math.isfinite(v) or (mode=="log" and v<=0) for v in (a,b)) or a>b:
        raise ValueError("invalid bounds")
    return (a,b)
def review(values,observed,*,mode="linear",vmin=None,vmax=None):
    expected=expected_bounds(values,mode=mode,vmin=vmin,vmax=vmax)
    if len(observed)!=2 or any(type(v) not in (int,float) or not math.isfinite(v) for v in observed):
        raise ValueError("finite observed bounds required")
    return {"accepted":all(math.isclose(a,b,rel_tol=1e-12,abs_tol=0.0) for a,b in zip(expected,observed)),
            "expected":list(expected),"observed":list(observed),"collapsed":expected[0]!=expected[1] and observed[0]==observed[1]}
