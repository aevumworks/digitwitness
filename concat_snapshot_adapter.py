"""Snapshot only possibly overlapping inputs before a bounded 1-D concatenate."""
def concatenate_snapshot(parts,out):
    import numpy as np
    if type(parts) not in (tuple,list) or not 1<=len(parts)<=4096:
        raise ValueError("bounded segment roster")
    if type(out) is not np.ndarray or out.ndim!=1 or not 1<=out.size<=1000000 or not out.flags.writeable:
        raise ValueError("writable bounded output vector")
    if out.dtype not in (np.dtype("int32"),np.dtype("int64"),np.dtype("float64")):
        raise ValueError("explicit supported native dtype")
    if out.size>1 and abs(out.strides[0])<out.dtype.itemsize:
        raise ValueError("overlapping output slots")
    if any(type(x) is not np.ndarray or x.ndim!=1 or x.dtype!=out.dtype for x in parts):
        raise ValueError("same-dtype vector segments required")
    if sum(x.size for x in parts)!=out.size:
        raise ValueError("output length")
    # Conservative may-share analysis before any destination write.
    snapshots=tuple(x.copy() if np.may_share_memory(x,out) else x for x in parts)
    return np.concatenate(snapshots,out=out)
