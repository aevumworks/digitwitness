"""Explicit owned NumPy snapshot of supported Arrow fixed-width arrays."""
def owned_snapshot(array):
    import numpy as np
    import pyarrow as pa
    if not isinstance(array,(pa.Array,pa.ChunkedArray)):raise ValueError("Arrow array required")
    typ=array.type
    temporal=(pa.types.is_timestamp(typ) and typ.tz is None) or pa.types.is_duration(typ)
    numeric=pa.types.is_int64(typ) or pa.types.is_float64(typ)
    if not (temporal or numeric) or not 1<=len(array)<=1000000 or (numeric and array.null_count):
        raise ValueError("supported fixed-width snapshot profile required")
    view=array.to_numpy(zero_copy_only=False)
    result=np.array(view,copy=True,order="C")
    if not result.flags.writeable or not result.flags.owndata or np.shares_memory(result,view):
        raise ValueError("snapshot ownership could not be established")
    return result

def assess(shared_source,writeable,source_change_visible,write_visible_in_source,values_match):
    """Keep ownership, mutability and actual value preservation separate."""
    flags=(shared_source,writeable,source_change_visible,write_visible_in_source,values_match)
    if any(type(v) is not bool for v in flags):raise ValueError("explicit observed Boolean evidence required")
    return {"matches":not shared_source and writeable and not source_change_visible and not write_visible_in_source and values_match,
            "shared_source":shared_source,"writeable":writeable,"source_change_visible":source_change_visible,
            "write_visible_in_source":write_visible_in_source,"values_match":values_match}
