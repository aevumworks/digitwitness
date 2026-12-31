"""Independent left-join row-pair identity under explicit null-key policy."""
from collections import Counter,defaultdict
MAX_ROWS=100000

def expected(left,right,match_nulls,*,inner=False):
    if type(match_nulls) is not bool or type(inner) is not bool:raise ValueError("explicit Boolean policy")
    width=None
    def parse(rows):
        nonlocal width
        if type(rows) is not list or len(rows)>MAX_ROWS:raise ValueError("bounded row list")
        seen=set()
        for row in rows:
            if type(row) is not dict or set(row)!={"id","key"}:raise ValueError("explicit id and key required")
            id,key=row["id"],row["key"]
            if type(id) is not str or not id or id in seen:raise ValueError("unique row identity")
            if type(key) is not list or not 1<=len(key)<=4 or any(type(v) not in (int,str,type(None)) for v in key):raise ValueError("literal key parts")
            if width is None:width=len(key)
            if len(key)!=width:raise ValueError("inconsistent key width")
            seen.add(id)
            yield id,tuple(key)
    by_key=defaultdict(list)
    for id,key in parse(right):
        if match_nulls or None not in key:by_key[key].append(id)
    result=[]
    for id,key in parse(left):
        candidates=by_key.get(key,[]) if match_nulls or None not in key else []
        if len(result)+(len(candidates) or (0 if inner else 1))>MAX_ROWS:raise ValueError("pair roster exceeds budget")
        if candidates:result.extend((id,r) for r in candidates)
        elif not inner:result.append((id,None))
    return result

def review(left,right,match_nulls,observed,*,inner=False):
    wanted=Counter(expected(left,right,match_nulls,inner=inner))
    if type(observed) is not list or len(observed)>MAX_ROWS:raise ValueError("bounded output roster")
    actual=Counter()
    for pair in observed:
        if not isinstance(pair,(list,tuple)) or len(pair)!=2 or type(pair[0]) is not str or not pair[0] or (pair[1] is not None and (type(pair[1]) is not str or not pair[1])):
            raise ValueError("invalid output pair")
        actual[tuple(pair)]+=1
    return {"accepted":wanted==actual,"expected_pairs":sum(wanted.values()),"observed_pairs":sum(actual.values()),
            "missing_occurrences":sum((wanted-actual).values()),"extra_occurrences":sum((actual-wanted).values())}

def main():
    import argparse,hashlib,json
    from pathlib import Path
    from scalar_table_search import read
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("plan",type=Path);parser.add_argument("observed",type=Path)
    parser.add_argument("--plan-sha256",required=True);a=parser.parse_args()
    try:
        raw,plan=read(a.plan)
        if hashlib.sha256(raw).hexdigest()!=a.plan_sha256:raise ValueError("approved plan pin")
        if type(plan) is not dict or set(plan)!={"left","right","match_nulls","inner"}:raise ValueError("explicit plan shape")
        _,obs=read(a.observed)
        result=review(plan["left"],plan["right"],plan["match_nulls"],obs,inner=plan["inner"])
    except (ValueError,OSError,TypeError,RecursionError):parser.exit(2,"join pair evidence unavailable\n")
    print(json.dumps(result,sort_keys=True))
    return 0 if result["accepted"] else 1
if __name__=="__main__":raise SystemExit(main())
