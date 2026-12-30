"""Exact output shape for a restricted NumPy FFT axis/length contract."""
ONE={"fft","ifft","rfft","irfft","hfft","ihfft"}
MANY={"fft2","ifft2","rfft2","irfft2","fftn","ifftn","rfftn","irfftn"}
FORWARD_HALF={"rfft","ihfft","rfft2","rfftn"}
INVERSE_HALF={"irfft","hfft","irfft2","irfftn"}

def expected_shape(shape,kind,axes,lengths=None):
    if type(kind) is not str or kind not in ONE|MANY or type(shape) not in (list,tuple) or not 1<=len(shape)<=16 or any(type(x) is not int or not 1<=x<=2**31-1 for x in shape):
        raise ValueError("unsupported input shape or transform")
    if type(axes) not in (list,tuple) or not 1<=len(axes)<=len(shape) or (kind in ONE and len(axes)!=1) or any(type(a) is not int or not -len(shape)<=a<len(shape) for a in axes):
        raise ValueError("explicit axes required")
    normalized=[a%len(shape) for a in axes]
    if len(set(normalized))!=len(normalized):raise ValueError("duplicate axes")
    if lengths is not None and (type(lengths) not in (list,tuple) or len(lengths)!=len(axes) or any(type(n) is not int or not 1<=n<=2**31-1 for n in lengths)):
        raise ValueError("explicit positive lengths or defaults required")
    out=list(shape)
    for i,a in enumerate(normalized):
        n=shape[a] if lengths is None else lengths[i]
        if i==len(normalized)-1:
            if kind in FORWARD_HALF:n=n//2+1
            elif kind in INVERSE_HALF and lengths is None:n=2*(n-1)
        if n<=0:raise ValueError("invalid inferred length")
        out[a]=n
    return tuple(out)

def require_shape(shape,kind,axes,lengths,out):
    if type(out) not in (tuple,list) or any(type(x) is not int for x in out) or tuple(out)!=expected_shape(shape,kind,axes,lengths):
        raise ValueError("output shape differs from approved transform")

def copy_verified(shape,kind,axes,lengths,result,out):
    """Copy an already computed no-out result without broadcasting or casting."""
    import numpy as np
    if type(result) is not np.ndarray or type(out) is not np.ndarray:
        raise ValueError("ordinary ndarray required")
    require_shape(shape,kind,axes,lengths,out.shape)
    require_shape(shape,kind,axes,lengths,result.shape)
    if result.dtype!=out.dtype or not out.flags.writeable:
        raise ValueError("exact writable output dtype required")
    np.copyto(out,result,casting="no")
    return out
