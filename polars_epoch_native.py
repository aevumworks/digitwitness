"""Actual local SQLContext temporal projections, independent integer oracle."""
import datetime as dt
from fractions import Fraction
import json
import polars as pl
from exact_epoch_projection import project,SCALES

def native():
    rows=[]
    factors={"us":1000000,"ms":1000}
    dates=(dt.datetime(1500,1,1),dt.datetime(1677,9,20),dt.datetime(1970,1,1),dt.datetime(2262,4,12),dt.datetime(9999,12,31,23,59,59))
    epoch=dt.datetime(1970,1,1)
    for unit in ("ms","us","ns","day"):
        if unit=="day":
            ticks=[(d.date()-epoch.date()).days for d in dates]+[-1,0,1,None]
            dtype=pl.Date
        else:
            factor=SCALES[unit]
            ticks=[-factor-1,-factor,-factor+1,-1,0,1,factor-1,factor,factor+1,None]
            if unit in factors:
                ticks += [(d-epoch).days*86400*factor+(d-epoch).seconds*factor for d in dates]
            else:ticks += [-(1<<63)+1,(1<<63)-1]
            dtype=pl.Datetime(unit)
        ids=[str(i) for i in range(len(ticks))]
        frame=pl.DataFrame({"id":ids,"ts":pl.Series(ticks,dtype=pl.Int32 if unit=="day" else pl.Int64).cast(dtype)})
        oracle=project(list(zip(ids,ticks)),unit)
        readback=frame.select(pl.col("ts").cast(pl.Int64))["ts"].to_list()
        assert readback==ticks
        candidate=project(list(zip(ids,readback)),unit)
        assert candidate==oracle
        # Independent rational expected values (not the adapter's decimal formula).
        expected=[None if t is None else Fraction(t*86400) if unit=="day" else Fraction(t,SCALES[unit]) for t in ticks]
        assert [None if s is None else Fraction(s) for _,s in candidate["rows"]]==expected
        ctx=pl.SQLContext(frames={"t":frame.lazy()},eager=False)
        for expr in ("EXTRACT(EPOCH FROM ts)","DATE_PART('epoch', ts)"):
            result={"unit":unit,"expression":expr,"count":len(ticks),"oracle_nonnegative":oracle["nonnegative_ids"],"candidate_matches":True,"exact_seconds":[v for _,v in oracle["rows"]]}
            try:
                df=ctx.execute(f"SELECT id,{expr} AS ep FROM t").collect()
                assert df["id"].to_list()==ids
                observed=df["ep"].to_list()
                result["native_values"]=observed
                result["native_null_for_value"]=[i for i,v,e in zip(ids,observed,expected) if v is None and e is not None]
                result["native_wrong_float"]=[i for i,v,e in zip(ids,observed,expected) if v is not None and (e is None or v!=float(e))]
                result["status"]="returned"
            except Exception as exc:
                result.update(status="error",error=type(exc).__name__)
            try:
                filtered=ctx.execute(f"SELECT id FROM t WHERE {expr} >= 0").collect()
                result["native_nonnegative"]=filtered["id"].to_list()
            except Exception as exc:result["filter_error"]=type(exc).__name__
            rows.append(result)
    return rows
if __name__=="__main__":print(json.dumps(native(),sort_keys=True,indent=2,allow_nan=False))
