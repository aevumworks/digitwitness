"""Exact reference for a bounded SQL ROWS count over materialized nullable inputs."""
from collections import defaultdict


def counts(rows, lower, upper):
    """Return (id,count) in input order, partition by p/order by key,id.

    Each row is (id, p, key, value-or-None, bool-or-None).
    Offsets are inclusive; None lower/upper denotes unbounded preceding/following.
    This only models deterministic, already-materialized inputs and ROWS frames.
    """
    if type(rows) is not list or len(rows)>100_000:
        raise ValueError("bounded materialized rows required")
    if any(v is not None and (type(v) is not int or abs(v)>100_000) for v in (lower,upper)) or (lower is not None and upper is not None and lower>upper):
        raise ValueError("invalid frame offsets")
    groups=defaultdict(list);seenset=set()
    for row in rows:
        if (type(row) not in (tuple,list) or len(row)!=5 or any(type(v) is not int for v in row[:3])
                or (row[3] is not None and type(row[3]) is not int)
                or (row[4] is not None and type(row[4]) is not bool) or row[0] in seenset):
            raise ValueError("explicit unique typed rows required")
        seenset.add(row[0]);groups[row[1]].append(row)
    out={}
    for group in groups.values():
        ordered=sorted(group,key=lambda r:(r[2],r[0]))
        prefix=[0]
        for row in ordered:
            prefix.append(prefix[-1]+(row[3] is not None and row[4] is True))
        n=len(ordered)
        for i,row in enumerate(ordered):
            a=0 if lower is None else max(0,min(n,i+lower))
            b=n if upper is None else max(0,min(n,i+upper+1))
            out[row[0]]=prefix[b]-prefix[a] if b>a else 0
    return [(r[0],out[r[0]]) for r in rows]
