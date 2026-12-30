import math,json,itertools,collections,io
from kurtosis_receipt import moments,exact_population_excess
from fractions import Fraction
import pyarrow as pa,pyarrow.compute as pc,numpy as np
rows=[];references={}
for n,layout,parts in itertools.product((2000000,2097151,2097152,2200000,4194304),("sorted","strided"),(1,2,4)):
    values=np.arange(n,dtype=np.float64)
    if n not in references:
        encoded=np.arange(n,dtype="<i8").tobytes()
        raw=moments(io.BytesIO(encoded))
        exact=exact_population_excess(*raw[:5])
        assert exact==Fraction(-6*(n*n+1),5*(n*n-1))
        references[n]=exact
    expect=float(references[n])
    if parts==1:arr=pa.array(values)
    elif layout=="sorted":arr=pa.chunked_array([pa.array(p) for p in np.array_split(values,parts)])
    else:arr=pa.chunked_array([pa.array(values[i::parts]) for i in range(parts)])
    result=pc.kurtosis(arr).as_py()
    state="matched" if math.isfinite(result) and abs(Fraction(result)-references[n])<=Fraction("1e-10") else "different"
    rows.append({"n":n,"layout":layout,"parts":parts,"result":repr(result),"expected":repr(expect),"state":state})
assert dict(collections.Counter(r["state"] for r in rows))=={"matched":22,"different":8}
print(json.dumps({"pyarrow":pa.__version__,"numpy":np.__version__,"counts":dict(collections.Counter(r["state"] for r in rows)),"rows":rows},sort_keys=True))
