"""Native grouped mean replay; run as python -m examples.pandas_group_mean_replay."""
import csv,io,hashlib,itertools,collections,json
import numpy as np,pandas as pd,numba
from grouped_integer_receipt import review,NULL
def csv_bytes(header,rows):
    out=io.StringIO(newline="");w=csv.writer(out,lineterminator="\n");w.writerow(header);w.writerows(rows);return out.getvalue().encode()
def key(x):return "missing" if pd.isna(x) else str(int(x))
counts=collections.Counter()
for keys,mask,dropna,sort in itertools.product(((0,0,1,1),(0,1,0,1),(0,1,2,3),(0,0,0,0),(None,1,None,1),(0,None,1,None)),itertools.product((False,True),repeat=4),(False,True),(False,True)):
    vals=[None if m else v for m,v in zip(mask,(2,6,-4,10))]
    source=csv_bytes(["group","amount"],[(key(k),NULL if v is None else v) for k,v in zip(keys,vals) if not(dropna and k is None)])
    pin=hashlib.sha256(source).hexdigest()
    g=pd.DataFrame({"key":np.array(keys,dtype=np.float64),"value":np.array(vals,dtype=np.float64)}).groupby("key",dropna=dropna,sort=sort)["value"]
    size=g.size();count=g.count();sums=g.sum(min_count=1)
    control=g.sum(engine="numba")/count.where(count>0)
    empty=bool((count==0).any())
    try:
        baseline=g.mean(engine="numba")
    except ZeroDivisionError:
        assert empty
        counts["numba_empty_error"]+=1
    else:
        assert not empty
        assert baseline.equals(control)
        counts["numba_nonempty_match"]+=1
    for route,mean in (("cython",g.mean(engine="cython")),("explicit",control)):
        rows=[(key(k),int(n),int(c),NULL if pd.isna(s) else int(s),NULL if pd.isna(m) else float(m).hex()) for k,n,c,s,m in zip(size.index,size,count,sums,mean)]
        assert all(list(map(key,size.index))==list(map(key,x.index)) for x in (count,sums,mean))
        header=["group","row_count","value_count","amount_sum","amount_mean_f64"]
        assert review(source,csv_bytes(header,rows),pin,True)["matched"]
        counts[route]+=1
        if rows:
            assert not review(source,csv_bytes(header,rows[:-1]),pin,True)["matched"];counts["omission_rejected"]+=1
            wrong=list(rows)
            old=wrong[0][-1];wrong[0]=wrong[0][:-1]+(0.0.hex() if old==NULL else NULL,)
            assert not review(source,csv_bytes(header,wrong),pin,True)["matched"];counts["mean_state_rejected"]+=1
assert counts=={"cython":384,"explicit":384,"numba_empty_error":192,"numba_nonempty_match":192,"omission_rejected":768,"mean_state_rejected":768}
print(json.dumps({"pandas":pd.__version__,"numpy":np.__version__,"numba":numba.__version__,"counts":dict(counts)},sort_keys=True))
