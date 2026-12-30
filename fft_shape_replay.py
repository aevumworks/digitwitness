"""Real NumPy FFT output-buffer contract, CPU synthetic arrays only."""
import itertools,json
import numpy as np
from fft_shape_receipt import ONE,MANY,expected_shape,require_shape,copy_verified

def replay():
    d={"numpy":np.__version__,"transforms":len(ONE|MANY),"cases":0,"shape_oracle_mismatch":0,"correct_out_mismatch":0,"correct_returned_candidate":0,"correct_buffer_mismatch":0,"correct_return_value_mismatch":0,"correct_rejected":0,"explicit_copy_mismatch":0,"explicit_copy_wrong_mutation":0,"explicit_copy_wrong_accepted":0,
       "wrong_out_accepted":0,"wrong_out_mutated":0,"wrong_out_preflight_mismatch":0,"correct_out_preflight_mismatch":0,"wrong_out_returned_candidate":0,"wrong_out_returned_other":0,"wrong_rejected_after_mutation":0}
    for kind,axis,explicit,norm in itertools.product(sorted(ONE|MANY),range(3),(False,True),("backward","ortho")):
        other=(axis+1)%3;singleton=(axis+2)%3
        shape=[3,3,3];shape[singleton]=1
        axes=[axis] if kind in ONE else [other,axis]
        # Keep non-last transformed lengths unchanged, including when s is explicit.
        length=[shape[a] for a in axes]
        if kind in ("irfft","hfft","irfft2","irfftn"):length[-1]=4
        lengths=length if explicit else None
        x=np.arange(np.prod(shape),dtype=np.float64).reshape(shape)
        fn=getattr(np.fft,kind)
        kw={"norm":norm}
        if kind in ONE:kw.update(axis=axes[0],n=lengths[0] if lengths else None)
        else:kw.update(axes=tuple(axes),s=tuple(lengths) if lengths else None)
        reference=fn(x,**kw);want=expected_shape(shape,kind,axes,lengths)
        d["shape_oracle_mismatch"]+=reference.shape!=want
        d["cases"]+=1
        correct=np.full(reference.shape,197,dtype=reference.dtype)
        try:require_shape(shape,kind,axes,lengths,correct.shape)
        except ValueError:d["correct_out_preflight_mismatch"]+=1
        try:
            actual=fn(x,out=correct,**kw)
            returned=actual.shape==reference.shape and np.allclose(actual,reference)
            wrote=np.allclose(correct,reference)
            d["correct_returned_candidate"]+=actual is correct
            d["correct_return_value_mismatch"]+=not returned
            d["correct_buffer_mismatch"]+=not wrote
            d["correct_out_mismatch"]+=not (returned and wrote)
        except ValueError:
            d["correct_rejected"]+=1;d["correct_out_mismatch"]+=1
        control=np.full(reference.shape,197,dtype=reference.dtype)
        returned=copy_verified(shape,kind,axes,lengths,reference,control)
        d["explicit_copy_mismatch"]+=not (returned is control and np.allclose(control,reference))
        wrong=list(reference.shape);wrong[singleton]=4
        out=np.full(wrong,197,dtype=reference.dtype)
        before=out.copy()
        try:copy_verified(shape,kind,axes,lengths,reference,out)
        except ValueError:pass
        else:d["explicit_copy_wrong_accepted"]+=1
        d["explicit_copy_wrong_mutation"]+=not np.array_equal(out,before)
        try:require_shape(shape,kind,axes,lengths,out.shape)
        except ValueError:pass
        else:d["wrong_out_preflight_mismatch"]+=1
        try:
            actual=fn(x,out=out,**kw);d["wrong_out_accepted"]+=1
            d["wrong_out_returned_candidate"]+=actual is out
            d["wrong_out_returned_other"]+=actual is not out
        except ValueError:
            d["wrong_rejected_after_mutation"]+=not np.array_equal(out,before)
        d["wrong_out_mutated"]+=not np.array_equal(out,before)
        for bad in (tuple(reference.shape)+(1,),tuple([reference.shape[j]+1 if j==axis else reference.shape[j] for j in range(3)])):
            try:require_shape(shape,kind,axes,lengths,bad)
            except ValueError:pass
            else:d["wrong_out_preflight_mismatch"]+=1
    return d

if __name__=="__main__":print(json.dumps(replay(),sort_keys=True,indent=2))
