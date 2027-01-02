"""Run exact opt-in adapter on actual native frames and overflow boundaries."""
import json
import pandas as pd
from nullable_add_receipt import audit
from nullable_add_native import frame,capture,run as prior
from nullable_add_exact import add_nullable_exact


def run():
    rows=[]
    for r in prior()["observations"]:
        a=frame(r["left"],r["dtype"]);b=frame(r["right"],r["dtype"])
        aa=a.copy(deep=True);bb=b.copy(deep=True)
        result=add_nullable_exact(a,b,dtype=r["dtype"])
        obs=capture(result)
        errors=audit(r["left"],r["right"],obs,r["dtype"])
        assert not errors and a.equals(aa) and b.equals(bb)
        rows.append(dict(case=r["variant"],dtype=r["dtype"],base=r["base"],
                         accepted=True,cells=obs,source_unchanged=True))
    cases=[("Int64",(1<<63)-1,1),("Int64",-(1<<63),-1),("UInt64",(1<<64)-1,1),
           ("Int64",(1<<63)-2,1),("Int64",-(1<<63)+1,-1),("UInt64",(1<<64)-2,1)]
    for dtype,a,b in cases:
        left=frame({"a":{"x":a}},dtype);right=frame({"a":{"x":b}},dtype)
        native=left.add(right,fill_value=0)
        try:
            out=add_nullable_exact(left,right,dtype=dtype)
            row=dict(case="boundary",dtype=dtype,left=str(a),right=str(b),accepted=True,
                     exact=str(out.loc["a","x"]),native=str(native.loc["a","x"]))
        except OverflowError:
            row=dict(case="boundary",dtype=dtype,left=str(a),right=str(b),accepted=False,
                     native=str(native.loc["a","x"]))
        assert int(left.loc["a","x"])==a and int(right.loc["a","x"])==b
        rows.append(row)
    good=frame({"a":{"x":1}},"Int64")
    invalid=[("float",pd.DataFrame({"x":[1.0]},index=["a"])),
             ("duplicate",pd.DataFrame({"x":pd.array([1,2],dtype="Int64")},index=["a","a"])),
             ("unsigned",frame({"a":{"x":1}},"UInt64"))]
    for case,bad in invalid:
        try:add_nullable_exact(good,bad,dtype="Int64")
        except ValueError:rows.append(dict(case=case,accepted=False))
        else:raise AssertionError("invalid input accepted")
    # Near the admitted cell budget, compare every cell to independent formulas.
    nrows,ncols=5000,20
    def val(side,i,j):
        if side=="L":
            if i>=4000 or j>=15 or (i+j)%11==0:return None
            return (1<<53)+2*i+3*j+1
        if i<1000 or j<5 or (2*i+j)%13==0:return None
        return (1<<53)+4*i+5*j+3
    def matrix(side,lo,hi,c0,c1):
        return pd.DataFrame({f"c{j:02d}":pd.array([val(side,i,j) for i in range(lo,hi)],dtype="Int64")
                             for j in range(c0,c1)}, index=[f"r{i:04d}" for i in range(lo,hi)])
    a=matrix("L",0,4000,0,15);b=matrix("R",1000,5000,5,20)
    native=a.add(b,fill_value=0)
    exact=add_nullable_exact(a,b,dtype="Int64")
    assert list(native.index)==list(exact.index) and list(native.columns)==list(exact.columns)
    native_bad=0;fixed_bad=0
    for j,c in enumerate(exact.columns):
        na=native[c].array;ea=exact[c].array
        for i in range(nrows):
            x,y=val("L",i,j),val("R",i,j)
            want=None if x is None and y is None else (x or 0)+(y or 0)
            for which,array in (("native",na),("fixed",ea)):
                got=array[i]
                # Python int retains the actual represented floating integer, rather than
                # using NumPy's mixed float/int equality (which can itself round).
                same=(got is pd.NA and want is None) or (got is not pd.NA and want is not None and int(got)==want and got==int(got))
                if not same:
                    if which=="native":native_bad+=1
                    else:fixed_bad+=1
    assert not fixed_bad and all(str(t)=="Int64" for t in exact.dtypes)
    return dict(pandas=pd.__version__,observations=rows,stress=dict(cells=nrows*ncols,native_value_errors=native_bad,exact_value_errors=fixed_bad))

if __name__=="__main__":print(json.dumps(run(),sort_keys=True,separators=(",",":")))
