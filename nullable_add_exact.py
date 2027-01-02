"""Explicit exact integer addition of uniformly typed nullable Pandas frames."""


def add_nullable_exact(left,right,*,dtype):
    """Outer-align unique string labels, zero-fill one missing operand.

    Both missing stays missing. Every nonmissing sum is computed in Python
    integers, with rejection on 64-bit overflow before output construction.
    Returns a new frame with sorted labels; does not preserve axis metadata.
    """
    import pandas as pd
    if dtype not in ("Int64","UInt64"):
        raise ValueError("select Int64 or UInt64 explicitly")
    for frame in (left,right):
        if not isinstance(frame,pd.DataFrame):
            raise ValueError("DataFrame inputs required")
        if (not frame.index.is_unique or not frame.columns.is_unique
            or any(not isinstance(k,str) for k in frame.index)
            or any(not isinstance(k,str) for k in frame.columns)
            or any(str(t)!=dtype for t in frame.dtypes)):
            raise ValueError("unique string labels and homogeneous declared nullable dtype required")
    rows=sorted(set(left.index)|set(right.index))
    columns=sorted(set(left.columns)|set(right.columns))
    if not rows or not columns or len(rows)*len(columns)>100000:
        raise ValueError("empty or excessive output roster")
    low,high=(-(1<<63),(1<<63)-1) if dtype=="Int64" else (0,(1<<64)-1)
    lp={r:i for i,r in enumerate(left.index)};rp={r:i for i,r in enumerate(right.index)}
    result={}
    for col in columns:
        la=left[col].array if col in left.columns else None
        ra=right[col].array if col in right.columns else None
        values=[]
        for row in rows:
            a=None if la is None or row not in lp else la[lp[row]]
            b=None if ra is None or row not in rp else ra[rp[row]]
            a=None if a is None or a is pd.NA else int(a)
            b=None if b is None or b is pd.NA else int(b)
            if a is None and b is None: values.append(None);continue
            v=(a or 0)+(b or 0)
            if not low<=v<=high:raise OverflowError(f"exact sum outside {dtype} at {row!r}/{col!r}")
            values.append(v)
        result[col]=pd.array(values,dtype=dtype)
    return pd.DataFrame(result,index=rows,columns=columns)
