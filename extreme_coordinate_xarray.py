"""In-memory numeric xarray locator; returns position and explicit label."""
import numpy as np

LIMIT = 200_000


def scalar(value):
    v=value.item() if hasattr(value,"item") else value
    if type(v) is float and np.isinf(v):
        return "+inf" if v>0 else "-inf"
    if type(v) not in (str,int,float):
        raise ValueError("unsupported scalar")
    return v


def locate(array, mode):
    if mode not in ("min","max") or not 1 <= len(array.dims) <= 8 or len(set(array.dims))!=len(array.dims):
        raise ValueError("require 1–8 unique dimensions and min/max mode")
    if not isinstance(array.data,np.ndarray) or array.size>LIMIT:
        raise ValueError("only bounded, eager NumPy-backed arrays")
    values=np.asarray(array.values)
    if values.dtype.kind not in "iuf" or values.dtype.itemsize>8:
        raise ValueError("only real integer/float values up to 64 bits")
    for dim in array.dims:
        if dim not in array.coords or array.coords[dim].dims!=(dim,):
            raise ValueError("require explicit one-dimensional coordinates")
        if any(type(scalar(v)) not in (str,int) for v in array.coords[dim].values):
            raise ValueError("coordinate labels must be strings or integers")
    if values.size==0:
        return None
    flat=values.ravel(order="C")
    valid=~np.isnan(flat) if flat.dtype.kind=="f" else np.ones(flat.shape,dtype=bool)
    positions=np.flatnonzero(valid)
    if not len(positions):
        return None
    live=flat[positions]
    offset=int(positions[(np.argmin if mode=="min" else np.argmax)(live)])
    indices=np.unravel_index(offset,values.shape,order="C")
    return {"value":scalar(flat[offset]),"coordinates":[
        {"dimension":dim,"position":int(i),"label":scalar(array.coords[dim].values[i])}
        for dim,i in zip(array.dims,indices)
    ]}
