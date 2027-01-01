"""Bounded native controls for horizontal shift, including wide ordinary frames."""
import json
import time
import warnings
import numpy as np
import pandas as pd
from column_shift import shift_columns


def controls():
    row_index = pd.Index([10, 10, 20], name="rows")
    types = ["int64", "float64", "Int64", "boolean", "string", "category",
             "datetime64[ns, UTC]", "timedelta64[ns]", "object"]
    vals = [[1,2,3],[1.5,np.nan,3.5],[1,None,3],[True,None,False],
            ["a",None,"c"],["a","b","a"],pd.date_range("2020",periods=3,tz="UTC"),
            [pd.Timedelta(days=1),None,pd.Timedelta(days=3)],[1,"a",None]]
    columns = [pd.Series(v,dtype=t,index=row_index) for t,v in zip(types,vals)]
    frames = []
    for col in columns:
        frames.append(pd.concat([col]*4,axis=1))
    frames.append(pd.concat(columns,axis=1))
    frames.append(pd.concat(columns[::-1],axis=1))
    for frame in frames:
        n=frame.shape[1]
        frame.columns=pd.Index([f"c{i%3}" for i in range(n)],name="cols")
        frame.attrs={"meta":{"source":"invented"}}
    multi=frames[-1].copy()
    multi.columns=pd.MultiIndex.from_tuples([(i%2,i%3) for i in range(multi.shape[1])],names=["g","n"])
    unique = frames[-1].reset_index(drop=True)
    unique.columns = pd.RangeIndex(unique.shape[1], name="unique")
    unique.flags.allows_duplicate_labels = False
    frames += [multi,frames[-1].iloc[:0],frames[-1].iloc[:,:0]]
    # Vary ordering and actual values; the oracle below is positional.
    rng=np.random.default_rng(1234)
    for _ in range(15):
        choice=rng.integers(0,len(columns),size=int(rng.integers(1,13)))
        f=pd.concat([columns[i] for i in choice],axis=1)
        f.columns=pd.Index([f"x{i%3}" for i in range(len(choice))])
        frames.append(f)
    checks=0
    for frame in frames:
        native_before=frame.copy(deep=True)
        n=frame.shape[1]
        for p in sorted({-n-1,-n,-3,-1,0,1,3,n,n+1}):
            native=frame.shift(p,axis=1)
            ours=shift_columns(frame,p)
            pd.testing.assert_frame_equal(native,ours)
            if len(frame) and n:
                boundary = frame.iloc[:, 0 if p>0 else -1].shift(len(frame))
                for j in range(n):
                    source = j-p
                    wanted = frame.iloc[:, source] if 0<=source<n else boundary
                    pd.testing.assert_series_equal(ours.iloc[:,j],wanted,
                                                   check_names=False)
            assert native.attrs==ours.attrs
            assert native.flags.allows_duplicate_labels==ours.flags.allows_duplicate_labels
            pd.testing.assert_frame_equal(frame,native_before)
            checks+=1
    # Mutating numeric output or input must not change the other frame.
    for p in (-2,2):
        frame=pd.DataFrame(np.arange(48).reshape(6,8))
        before=frame.copy()
        out=shift_columns(frame,p)
        kept=0 if p<0 else 2
        out.iloc[0,kept]=-100
        pd.testing.assert_frame_equal(frame,before)
        out1=shift_columns(frame,p)
        before1=out1.copy()
        frame.iloc[1,2 if p<0 else 0]=-200
        pd.testing.assert_frame_equal(out1,before1)
        checks+=2
    for p in (-1,0,1):
        try:
            expected=unique.shift(p,axis=1)
        except ValueError as error:
            try:
                shift_columns(unique,p)
            except ValueError as actual:
                assert str(actual)==str(error)
            else:
                raise AssertionError("native failure was hidden")
        else:
            pd.testing.assert_frame_equal(expected,shift_columns(unique,p))
        checks+=1
    a=pd.DataFrame([[1,2],[3,4]])
    a.attrs={"meta":{"source":"invented"}}
    b=shift_columns(a,1)
    b.attrs["meta"]["source"]="changed"
    assert a.attrs["meta"]["source"]=="invented"
    return checks+1


def benchmark():
    out=[]
    for dtype in ("int64","float64"):
        for n,k in [(500,200),(1000,500),(2000,1000)]:
            frame=pd.DataFrame(np.arange(200*n,dtype=dtype).reshape(200,n))
            measurements=[]
            results=[]
            for function in (lambda:frame.shift(k,axis=1),lambda:shift_columns(frame,k)):
                elapsed=[]; counts=[]
                for _ in range(3):
                    with warnings.catch_warnings(record=True) as seen:
                        warnings.simplefilter("always")
                        start=time.perf_counter();r=function();elapsed.append(time.perf_counter()-start)
                        counts.append(sum(issubclass(w.category,pd.errors.PerformanceWarning) for w in seen))
                measurements.append({"median_seconds":round(float(np.median(elapsed)),6),"warning_counts":counts})
                results.append(r)
            pd.testing.assert_frame_equal(*results)
            out.append({"dtype":dtype,"rows":200,"columns":n,"offset":k,
                        "native":measurements[0],"one_shot":measurements[1]})
    return out


if __name__=="__main__":
    print(json.dumps({"pandas":pd.__version__,"numpy":np.__version__,
                      "controls":controls(),"timings":benchmark()},sort_keys=True,indent=2))
