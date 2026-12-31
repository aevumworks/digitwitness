"""Preserve uncertainty in null-count aggregates of an approved flat-column roster."""
import argparse,hashlib,json
from pathlib import Path

def count(x):return type(x) is int and 0<=x<=10**12

def bounds(rows):
    if type(rows) is not list or not 1<=len(rows)<=10000:raise ValueError('bounded group roster')
    seen=set();lower=upper=total=0;unknown=[]
    for r in rows:
        if type(r) is not dict or set(r)!={'id','rows','null_count'} or type(r['id']) is not str or not r['id'] or len(r['id'])>128 or r['id'] in seen or not count(r['rows']):
            raise ValueError('unique flat group identity and row count')
        seen.add(r['id']);total+=r['rows']
        n=r['null_count']
        if n is None:
            upper+=r['rows'];unknown.append(r['id'])
        else:
            if not count(n) or n>r['rows']:raise ValueError('impossible null count')
            lower+=n;upper+=n
    return dict(rows=total,lower=lower,upper=upper,exact=lower if lower==upper else None,unknown_groups=unknown)

def review(plan,actual):
    ref=bounds(plan)
    if type(actual) is not dict or set(actual)!={'lower','upper','exact'} or any(type(actual[k]) is not int or not 0<=actual[k]<=10**16 for k in ('lower','upper')) or actual['lower']>actual['upper'] or (actual['exact'] is not None and (type(actual['exact']) is not int or not 0<=actual['exact']<=10**16)):
        raise ValueError('bounded claimed interval and exact/null')
    return {**ref,'reported':actual,'matched':all(ref[k]==actual[k] for k in ('lower','upper','exact')),'unsupported_exact':actual['exact'] is not None and ref['exact'] is None}

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('plan',type=Path);p.add_argument('actual',type=Path);p.add_argument('--plan-sha256',required=True);a=p.parse_args()
    def read(path):
        with path.open('rb') as f:b=f.read(2*1024*1024+1)
        if len(b)>2*1024*1024:raise ValueError('byte budget')
        return b
    def unique(pairs):
        d={}
        for k,v in pairs:
            if k in d:raise ValueError('duplicate key')
            d[k]=v
        return d
    try:
        raw=read(a.plan)
        if hashlib.sha256(raw).hexdigest()!=a.plan_sha256:raise ValueError('plan pin')
        r=review(json.loads(raw,object_pairs_hook=unique),json.loads(read(a.actual),object_pairs_hook=unique))
    except (ValueError,TypeError,OSError,RecursionError):p.exit(2,'null count evidence unavailable\n')
    print(json.dumps(r,sort_keys=True));return int(not r['matched'])
if __name__=='__main__':raise SystemExit(main())
