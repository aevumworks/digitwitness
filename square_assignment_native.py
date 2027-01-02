"""Actual SciPy square assignments versus exact integer enumeration and dual certificate."""
import itertools,json,random
import numpy as np
import scipy
from scipy.optimize import linear_sum_assignment
from square_assignment_exact import center,certify,review

def cases():
    for base in (0,2**53,2**60,-2**60):
        for seed in range(36):
            r=random.Random(seed)
            a=[[base+r.randrange(16)+j*7 for j in range(4)] for i in range(4)]
            yield dict(rows=[f"r{i}" for i in range(4)],columns=[f"c{i}" for i in range(4)],costs=a)

def run():
    result=[]
    for i,p in enumerate(cases()):
        a=p["costs"];n=len(a)
        expected=min(sum(a[i][j] for i,j in enumerate(q)) for q in itertools.permutations(range(n)))
        def solve(data):
            rr,cc=linear_sum_assignment(np.asarray(data,dtype=np.int64))
            pairs={p["rows"][int(r)]:p["columns"][int(c)] for r,c in zip(rr,cc)}
            actual=sum(a[int(r)][int(c)] for r,c in zip(rr,cc))
            return pairs,actual
        raw,rawcost=solve(a);normalized=center(p);good,cost=solve(normalized["costs"])
        assert cost==expected
        assert review(p,certify(p,good))["accepted"]
        try:valid=review(p,certify(p,raw))["accepted"]
        except ValueError:valid=False
        assert valid==(rawcost==expected)
        result.append(dict(case=i,raw_gap=rawcost-expected,centered_gap=cost-expected,raw_certified=valid))
    larger=[]
    for seed in range(6):
        n=64;r=random.Random(seed)
        row=[r.randrange(-20,21)*2**50 for _ in range(n)]
        col=[r.randrange(-20,21)*2**50 for _ in range(n)]
        a=[[2**60+row[i]+col[j]+r.randrange(256) for j in range(n)] for i in range(n)]
        p=dict(rows=[f"r{i}" for i in range(n)],columns=[f"c{i}" for i in range(n)],costs=a)
        def solved(data):
            rr,cc=linear_sum_assignment(np.asarray(data,dtype=np.int64))
            pairs={p["rows"][int(i)]:p["columns"][int(j)] for i,j in zip(rr,cc)}
            return pairs,sum(a[int(i)][int(j)] for i,j in zip(rr,cc))
        raw,rawcost=solved(a);good,cost=solved(center(p)["costs"])
        assert review(p,certify(p,good))["accepted"]
        try:valid=review(p,certify(p,raw))["accepted"]
        except ValueError:valid=False
        assert valid==(rawcost==cost)
        larger.append(dict(case=seed,n=n,raw_gap=rawcost-cost,centered_certified=True))
    return dict(scipy=scipy.__version__,numpy=np.__version__,observations=result,larger=larger)
if __name__=="__main__":print(json.dumps(run(),sort_keys=True,separators=(",",":")))
