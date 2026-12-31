"""Exact cumulative RANGE count over explicit integer/NULL peer keys."""
from collections import defaultdict


def prefix_counts(rows, *, descending=False, nulls_first=False):
    """Return (id,count) in input order for RANGE UNBOUNDED PRECEDING...CURRENT ROW.

    Rows are (id, partition, nullable integer key, nullable integer value,
    true/false/null condition). All equal order keys are peers, including NULL.
    One explicit order key only; not a general RANGE-offset or SQL parser.
    """
    if (type(rows) is not list or len(rows)>100_000 or type(descending) is not bool
            or type(nulls_first) is not bool):
        raise ValueError("bounded explicit ordered rows required")
    grouped=defaultdict(lambda:defaultdict(int))
    seen=set()
    for r in rows:
        if (type(r) not in (tuple,list) or len(r)!=5 or type(r[0]) is not int or type(r[1]) is not int
                or (r[2] is not None and type(r[2]) is not int)
                or (r[3] is not None and type(r[3]) is not int)
                or (r[4] is not None and type(r[4]) is not bool) or r[0] in seen):
            raise ValueError("unique typed materialized rows required")
        seen.add(r[0]);grouped[r[1]][r[2]]+=int(r[3] is not None and r[4] is True)
    result={}
    for part,by_key in grouped.items():
        keys=sorted((k for k in by_key if k is not None),reverse=descending)
        if None in by_key:
            if nulls_first:keys.insert(0,None)
            else:keys.append(None)
        current=0
        for key in keys:
            current+=by_key[key];result[(part,key)]=current
    return [(r[0],result[r[1],r[2]]) for r in rows]
