"""Capture controlled synthetic FFT output; not a numerical accuracy oracle."""
import argparse,json,math
import numpy as np
from fft_shape_receipt import ONE,expected_shape,copy_verified
from fft_shape_review import read,decode,sha,roster
def capture(raw,route):
    rows=[]
    for c in roster(decode(raw)["cases"]).values():
        shape=c["input_shape"];axes=c["axes"];lengths=c["lengths"];kind=c["transform"]
        expected_shape(shape,kind,axes,lengths)
        if math.prod(shape)>1000 or len(shape)!=3 or shape.count(1)!=1 or lengths is not None and any(x>16 for x in lengths):raise ValueError("small diagnostic only")
        x=np.arange(math.prod(shape),dtype=np.float64).reshape(shape);fn=getattr(np.fft,kind)
        kw={"axis":axes[0],"n":lengths[0] if lengths else None} if kind in ONE else {"axes":tuple(axes),"s":tuple(lengths) if lengths else None}
        reference=fn(x,**kw);dst_shape=list(reference.shape)
        if route=="wrong":dst_shape[shape.index(1)]=4
        out=np.full(dst_shape,197,dtype=reference.dtype)
        ret=copy_verified(shape,kind,axes,lengths,reference,out) if route=="copy" else fn(x,out=out,**kw)
        rows.append({"id":c["id"],"returned_shape":list(ret.shape),"buffer_shape":list(out.shape),"dtype":str(out.dtype),
                     "same_buffer":ret is out,"return_equal_reference":bool(ret.shape==reference.shape and np.allclose(ret,reference)),
                     "buffer_equal_reference":bool(out.shape==reference.shape and np.allclose(out,reference))})
    return {"schema":"fft-destination-capture-v1","plan_sha256":sha(raw),"cases":rows}
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("plan");p.add_argument("route",choices=("correct","wrong","copy"));a=p.parse_args()
    print(json.dumps(capture(read(a.plan),a.route),sort_keys=True,separators=(",",":")))
