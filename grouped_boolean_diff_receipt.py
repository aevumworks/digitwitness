"""Exact grouped boolean change receipt: null-aware XOR, source order."""
from collections import defaultdict

def reference(rows,periods):
    if type(periods) is not int or abs(periods)>100000 or type(rows) is not list or not 1<=len(rows)<=100000:
        raise ValueError("bounded rows and lag")
    groups=defaultdict(list);seen=set()
    for row in rows:
        if type(row) is not dict or set(row)!={"id","group","value"}:raise ValueError("row")
        ident,group,v=(row[k] for k in ("id","group","value"))
        if type(ident) is not str or not 1<=len(ident)<=128 or ident in seen or type(group) is not str or not 1<=len(group)<=128 or (v is not None and type(v) is not bool):
            raise ValueError("unique identity, group and boolean/null required")
        seen.add(ident);groups[group].append((ident,v))
    result={}
    for group in groups.values():
        for i,(ident,v) in enumerate(group):
            j=i-periods
            other=group[j][1] if 0<=j<len(group) else None
            result[ident]=None if other is None or v is None else v!=other
    return result

def review(rows,periods,observed):
    expected=reference(rows,periods)
    if type(observed) is not dict or set(observed)!=set(expected):raise ValueError("result identity roster")
    different=[]
    for ident,want in expected.items():
        got=observed[ident]
        # bool is a subclass of int; numeric 1/0 is not a boolean result.
        if type(got) is not type(want) or got!=want:different.append(ident)
    return {"matched":not different,"different_ids":different,"rows":len(rows)}
