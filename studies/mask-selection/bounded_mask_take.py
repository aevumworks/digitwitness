"""Reuse one bounded index block across aligned one-dimensional numeric columns."""
def select(columns,mask,*,max_index_bytes):
    import numpy as np
    if type(columns) not in (list,tuple) or not 1<=len(columns)<=64:
        raise ValueError("bounded column roster")
    if type(mask) is not np.ndarray or mask.ndim!=1 or mask.dtype!=np.bool_ or not mask.flags.c_contiguous:
        raise ValueError("contiguous one-dimensional boolean mask")
    allowed={np.dtype(t) for t in (np.bool_,np.int8,np.int16,np.int32,np.int64,np.uint8,np.uint16,np.uint32,np.uint64,np.float16,np.float32,np.float64,np.complex64,np.complex128)}
    for a in columns:
        if type(a) is not np.ndarray or a.ndim!=1 or a.shape!=mask.shape or not a.flags.c_contiguous or not a.dtype.isnative or a.dtype not in allowed:
            raise ValueError("aligned contiguous native-endian numeric columns")
    width=np.dtype(np.intp).itemsize
    if type(max_index_bytes) is not int or not width<=max_index_bytes<=2**31:
        raise ValueError("explicit index-byte budget")
    chunk=max_index_bytes//width
    total=int(np.count_nonzero(mask));outputs=[np.empty(total,a.dtype) for a in columns]
    pos=0;largest=0
    for start in range(0,len(mask),chunk):
        stop=min(start+chunk,len(mask))
        ix=np.flatnonzero(mask[start:stop]);n=len(ix);largest=max(largest,ix.nbytes)
        if pos+n>total:raise ValueError("mask changed during selection")
        if n:
            for x,out in zip(columns,outputs):
                np.take(x[start:stop],ix,out=out[pos:pos+n],mode="clip")
        pos+=n
        del ix
    if pos!=total:raise ValueError("mask changed during selection")
    return outputs,{"selected":total,"index_bytes_peak":largest,"index_bytes_bound":max_index_bytes,
                    "output_bytes":sum(x.nbytes for x in outputs),"chunk_rows":chunk}
