"""Opt-in lossless physical temporal snapshot with a separate validity array."""
MIN=-2**63

def needs_validity(words,valid):
    if type(words) not in (list,tuple) or type(valid) not in (list,tuple) or len(words)!=len(valid):
        raise ValueError("aligned word and validity rosters required")
    for w,v in zip(words,valid):
        if type(w) is not int or not MIN<=w<2**63 or type(v) is not bool:
            raise ValueError("int64 words and Boolean validity required")
    return any(w==MIN and v for w,v in zip(words,valid))

def temporal_sidecar(array):
    import numpy as np
    import pyarrow as pa
    if not isinstance(array,(pa.Array,pa.ChunkedArray)):
        raise ValueError("Arrow array required")
    typ=array.type
    if not ((pa.types.is_timestamp(typ) and typ.tz is None) or pa.types.is_duration(typ)) or not 1<=len(array)<=1_000_000:
        raise ValueError("nonempty timezone-naive temporal profile required")
    words=np.empty(len(array),dtype=np.int64)
    valid=np.empty(len(array),dtype=np.bool_)
    start=0
    for chunk in array.chunks if isinstance(array,pa.ChunkedArray) else [array]:
        n=len(chunk)
        if not n:continue
        # View the same-width integer value buffer instead of converting timestamps.
        raw=chunk.view(pa.int64()).buffers()[1]
        values=np.frombuffer(raw,dtype=np.int64,count=n,offset=chunk.offset*8)
        mask=chunk.is_valid().to_numpy(zero_copy_only=False)
        words[start:start+n]=np.where(mask,values,0)
        valid[start:start+n]=mask
        start+=n
    return str(typ),words,valid

def restore(kind,words,valid):
    import numpy as np
    import pyarrow as pa
    supported={str(t):t for unit in ("s","ms","us","ns") for t in (pa.timestamp(unit),pa.duration(unit))}
    if not isinstance(kind,str) or kind not in supported or not isinstance(words,np.ndarray) or not isinstance(valid,np.ndarray) or words.ndim!=1 or valid.shape!=words.shape or words.dtype!=np.dtype("int64") or valid.dtype!=np.dtype("bool") or not 1<=len(words)<=1_000_000:
        raise ValueError("invalid temporal sidecar")
    # Mask is explicit; NumPy's temporal NaT convention is never consulted.
    return pa.array(words,mask=~valid,type=pa.int64()).view(supported[kind])
