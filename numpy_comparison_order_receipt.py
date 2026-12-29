"""Explicit comparison contracts, avoiding implicit mixed-dtype accumulation.

Numeric pairwise comparison and Boolean accumulation are separate semantics.
The helpers do not emulate every NumPy implicit casting or reduction mode.
"""
import operator
OPS={"equal":operator.eq,"not_equal":operator.ne,"less":operator.lt,
     "less_equal":operator.le,"greater":operator.gt,"greater_equal":operator.ge}
DTYPES={"int8":(-128,127),"int32":(-2**31,2**31-1),
        "int64":(-2**63,2**63-1),"uint32":(0,2**32-1)}

def checked(op,dtype,flags,values):
    if type(op) is not str or type(dtype) is not str or op not in OPS or dtype not in DTYPES:raise ValueError("unsupported comparison profile")
    if type(flags) not in (list,tuple) or type(values) not in (list,tuple) or not 1<=len(values)<=100000 or len(flags)!=len(values):
        raise ValueError("nonempty equally sized vectors required")
    low,high=DTYPES[dtype]
    if any(type(v) is not bool for v in flags) or any(type(v) is not int or not low<=v<=high for v in values):
        raise ValueError("exact Boolean and bounded integer inputs required")

def expected(op,dtype,flags,values):
    checked(op,dtype,flags,values)
    cmp=OPS[op]
    out=[bool(values[0])]
    for v in values[1:]:out.append(cmp(out[-1],bool(v)))
    return {"binary":[cmp(int(f),v) for f,v in zip(flags,values)],"accumulate":out}

def explicit_numpy(op,dtype,flags,values):
    checked(op,dtype,flags,values)
    import numpy as np
    fn=getattr(np,op)
    numbers=np.array(values,dtype=dtype)
    # Encode the two intended operations directly, not by a shared dtype=
    # override on different signatures. The integer cast of Boolean is exact.
    binary=fn(np.array(flags,dtype=dtype),numbers)
    accumulated=fn.accumulate(numbers.astype(np.bool_))
    if binary.dtype!=np.dtype(bool) or accumulated.dtype!=np.dtype(bool):
        raise ValueError("unexpected comparison result dtype")
    return {"binary":binary.tolist(),"accumulate":accumulated.tolist()}
