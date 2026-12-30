"""Exact grouped boolean change receipt: null-aware XOR, source order."""
from collections import defaultdict

def _items(rows,periods):
    if type(periods) is not int or abs(periods)>100000 or type(rows) is not list or not 1<=len(rows)<=100000:
        raise ValueError("bounded rows and lag")
    groups=defaultdict(list);seen=set()
    for row in rows:
        if type(row) is not dict or set(row)!={"id","group","value"}:raise ValueError("row")
        ident,group,v=(row[k] for k in ("id","group","value"))
        if type(ident) is not str or not 1<=len(ident)<=128 or ident in seen or type(group) is not str or not 1<=len(group)<=128 or (v is not None and type(v) is not bool):
            raise ValueError("unique identity, group and boolean/null required")
        seen.add(ident);groups[group].append((ident,v))
    # All input rows are validated before the first result. The seen set
    # is no longer needed once the group roster is complete.
    del seen
    for group in groups.values():
        for i,(ident,v) in enumerate(group):
            j=i-periods
            other=group[j][1] if 0<=j<len(group) else None
            yield ident, None if other is None or v is None else v!=other

def reference(rows,periods):
    return dict(_items(rows,periods))

def review(rows,periods,observed):
    if type(observed) is not dict:raise ValueError("result identity roster")
    different=[]
    count=0
    for ident,want in _items(rows,periods):
        if ident not in observed:raise ValueError("result identity roster")
        count+=1
        got=observed[ident]
        # bool is a subclass of int; numeric 1/0 is not a boolean result.
        if type(got) is not type(want) or got!=want:different.append(ident)
    if count!=len(observed):raise ValueError("result identity roster")
    return {"matched":not different,"different_ids":different,"rows":len(rows)}


def verify_bytes(approved,observed,pin):
    import hashlib,json,math
    def unique(items):
        out={}
        for k,v in items:
            if k in out:raise ValueError("duplicate JSON key")
            out[k]=v
        return out
    def invalid(_):raise ValueError("nonfinite JSON")
    def parse(raw):
        if type(raw) is not bytes or not 1<=len(raw)<=32*1024*1024:raise ValueError("JSON bounds")
        return json.loads(raw.decode("utf8"),object_pairs_hook=unique,parse_constant=invalid)
    if type(approved) is not bytes or hashlib.sha256(approved).hexdigest()!=pin:
        raise ValueError("approved plan digest")
    plan=parse(approved);got=parse(observed)
    if type(plan) is not dict or set(plan)!={"periods","rows"}:raise ValueError("explicit lag/roster")
    if type(got) is not dict or set(got)!={"plan_sha256","values"} or got["plan_sha256"]!=pin:
        raise ValueError("observed identity")
    values=got["values"]
    if type(values) is not dict:raise ValueError("observed values unavailable")
    for v in values.values():
        if v is None or type(v) is bool:continue
        if type(v) not in (int,float) or not math.isfinite(v):raise ValueError("invalid captured scalar")
    report=review(plan["rows"],plan["periods"],values)
    return report|{"plan_sha256":pin,"observed_sha256":hashlib.sha256(observed).hexdigest()}


def main():
    import argparse,json
    from pathlib import Path
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("approved",type=Path);p.add_argument("observed",type=Path)
    p.add_argument("--require-plan-sha256",required=True);a=p.parse_args()
    try:
        with a.approved.open("rb") as f:approved=f.read(32*1024*1024+1)
        with a.observed.open("rb") as f:observed=f.read(32*1024*1024+1)
        result=verify_bytes(approved,observed,a.require_plan_sha256)
    except (OSError,ValueError,OverflowError,RecursionError):
        p.exit(2,"grouped boolean evidence unavailable\n")
    print(json.dumps(result,sort_keys=True));return int(not result["matched"])

if __name__=="__main__":
    raise SystemExit(main())
