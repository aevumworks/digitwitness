"""Exact positional projection of a sparse roster, without a dense index."""
from bisect import bisect_left, bisect_right
from itertools import pairwise

def project(length, positions, selection):
    if type(length) is not int or length < 0 or length > 2**31-1:
        raise ValueError("length outside signed int32 profile")
    if type(selection) is not slice or any(x is not None and type(x) is not int for x in (selection.start,selection.stop,selection.step)):
        raise ValueError("integer slice required")
    if type(positions) not in (list,tuple):
        raise ValueError("list or tuple of positions required")
    if any(type(p) is not int or not 0<=p<length for p in positions) or any(a>=b for a,b in pairwise(positions)):
        raise ValueError("sorted unique stored positions required")
    start,stop,step=selection.indices(length)
    count=len(range(start,stop,step))
    if not count:
        return (0,[])
    last=start+(count-1)*step
    lo=bisect_left(positions,min(start,last))
    hi=bisect_right(positions,max(start,last))
    order=range(lo,hi) if step>0 else range(hi-1,lo-1,-1)
    return count,[( (positions[i]-start)//step, i) for i in order if (positions[i]-start)%step==0]
