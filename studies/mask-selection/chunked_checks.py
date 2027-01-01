"""Deterministic byte-equivalence checks; no timing thresholds."""
import json
import numpy as np
from bounded_mask_take import select

def run():
    rng=np.random.default_rng(1542)
    comparisons=0
    dtypes=[np.bool_,np.int8,np.uint8,np.int16,np.uint16,np.int32,np.uint32,np.int64,np.uint64,np.float16,np.float32,np.float64,np.complex64,np.complex128]
    for n in (0,1,8,63,1024):
        cols=[(rng.integers(0,100,size=n)).astype(dtype) for dtype in dtypes]
        if n==8:
            bits=np.array([0,0x8000000000000000,0x7ff8000000000001,0x7ff8000000000002,0x7ff0000000000000,0xfff0000000000000,1,2],dtype=np.uint64)
            cols.append(bits.view(np.float64))
        for mask in (np.zeros(n,dtype=bool),np.ones(n,dtype=bool),rng.random(n)<.5):
            for budget in (np.dtype(np.intp).itemsize,3*np.dtype(np.intp).itemsize,64*np.dtype(np.intp).itemsize):
                got,receipt=select(cols,mask,max_index_bytes=budget)
                assert receipt["index_bytes_peak"]<=budget
                for x,out in zip(cols,got):
                    want=x[mask]
                    assert want.shape==out.shape and want.dtype==out.dtype and want.tobytes()==out.tobytes()
                    comparisons+=1
    cols=[np.arange(100,dtype=np.int32)]
    for bad in (cols[0][::2], cols[0].astype(object),cols[0].reshape(10,10)):
        try:select([bad],np.ones(len(bad),dtype=bool),max_index_bytes=64)
        except ValueError:pass
        else:raise AssertionError("invalid column accepted")
    try:select(cols,np.ones(100,dtype=bool),max_index_bytes=1)
    except ValueError:pass
    else:raise AssertionError("invalid budget accepted")
    return {"comparisons":comparisons,"numpy":np.__version__}

if __name__=="__main__":print(json.dumps(run(),sort_keys=True))
