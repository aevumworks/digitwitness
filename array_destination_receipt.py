"""Read-only receipt for explicitly named, distinct materialized array destinations."""
import hashlib

LIMIT=64*1024*1024

def record(value):
    import numpy as np
    if (type(value) is not np.ndarray or value.dtype.kind not in "biuf" or value.dtype.itemsize>8
            or value.ndim>8 or value.nbytes>LIMIT):
        raise ValueError("bounded ordinary numeric ndarray required")
    return {"shape":list(value.shape),"dtype":value.dtype.str,
            "sha256":hashlib.sha256(value.tobytes(order="C")).hexdigest()}

def review(approved,actual):
    """Expected records must be captured independently before writing destinations.

    Actual is an ordered list of (logical ID, ndarray); object identity is
    checked only within this process, not a shared-memory/alias guarantee.
    """
    if type(approved) is not list or type(actual) is not list or not 1<=len(approved)<=128 or len(actual)>128:
        raise ValueError("bounded approved and observed destination rosters required")
    expected={}
    for row in approved:
        if type(row) is not dict or set(row)!={"id","shape","dtype","sha256"}:raise ValueError("exact record")
        key=row["id"];shape=row["shape"];dtype=row["dtype"];h=row["sha256"]
        if (type(key) is not str or not 1<=len(key)<=128 or key in expected or type(shape) is not list or len(shape)>8
                or any(type(x) is not int or x<0 for x in shape) or type(dtype) is not str or len(dtype)>12
                or type(h) is not str or len(h)!=64 or any(c not in "0123456789abcdef" for c in h)):
            raise ValueError("unique typed approved destination")
        expected[key]={k:row[k] for k in ("shape","dtype","sha256")}
    seen={};objects=set();reused=[];total=0
    for row in actual:
        if type(row) not in (tuple,list) or len(row)!=2 or type(row[0]) is not str or row[0] in seen:
            raise ValueError("unique observed destination IDs required")
        key,value=row
        if id(value) in objects:reused.append(key)
        objects.add(id(value))
        rec=record(value);total+=value.nbytes
        if total>LIMIT:raise ValueError("aggregate byte budget")
        seen[key]=rec
    missing=[k for k in expected if k not in seen];extra=[k for k in seen if k not in expected]
    changed=[k for k in expected if k in seen and expected[k]!=seen[k]]
    order=[k for k in expected if k in seen]!=[k for k in seen if k in expected]
    return {"match":not(missing or extra or changed or reused or order),"missing_ids":missing,
            "extra_ids":extra,"changed_ids":changed,"reused_objects":reused,"order_changed":order}
