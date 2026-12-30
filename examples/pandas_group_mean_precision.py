"""Compare binary64 delivery of integer group means on two pinned pandas versions."""
import csv,io,hashlib,itertools,collections,json
from fractions import Fraction
import pandas as pd
from grouped_integer_receipt import review,NULL
def csv_bytes(header,rows):
    out=io.StringIO(newline="");w=csv.writer(out,lineterminator="\n");w.writerow(header);w.writerows(rows);return out.getvalue().encode()
counts=collections.Counter();differences=[]
for exponent,sign,n,offsets in itertools.product((52,53,54,60),(-1,1),(2,3,4),((0,1,2,3),(1,1,1,1),(0,0,1,1),(3,1,0,2))):
    v=[sign*((1<<exponent)+offset) for offset in offsets[:n]]
    src=csv_bytes(["group","amount"],[("G",x) for x in v]);pin=hashlib.sha256(src).hexdigest()
    # All sums fit int64 (max 4*2**60 + 12).
    series=pd.Series(v,dtype="int64");grp=series.groupby([0]*n)
    total=int(grp.sum().iloc[0]);valid=int(grp.count().iloc[0])
    exact=float(Fraction(sum(v),n))
    for route,value in (("native",float(grp.mean().iloc[0])),("sum_count",float(total/n)),("rational",exact)):
        out=csv_bytes(["group","row_count","value_count","amount_sum","amount_mean_f64"],[("G",n,valid,total,value.hex())]);r=review(src,out,pin,True)
        assert r["matched"]==(total==sum(v) and valid==n and value.hex()==exact.hex())
        counts[route+("_matched" if r["matched"] else "_different")]+=1
        if not r["matched"]:
            assert total==sum(v) and valid==n
            assert r["different_groups"]==[{"source_group_ordinal":0,"fields":["amount_mean_f64"]}]
            differences.append({"route":route,"inputs":v,"actual":value.hex(),"expected":exact.hex()})
assert counts["sum_count_matched"]==96 and counts["rational_matched"]==96
assert counts["native_matched"]+counts["native_different"]==96
if pd.__version__ in ("2.2.3","3.1.2"):
    assert counts["native_different"]=={"2.2.3":0,"3.1.2":6}[pd.__version__]
print(json.dumps({"pandas":pd.__version__,"counts":dict(counts),"differences":differences},sort_keys=True))
