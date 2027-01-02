"""Observe the actual scalar-boxing boundary and a fixed-offset index control."""
import json
from collections import Counter
from datetime import timezone,timedelta
import pandas as pd
import numpy as np
from extended_year_index import utc_microseconds,observed_stamp,build_index,verify_index

FIELDS=[(-400,2,29,0,1,2,3),(-1,12,31,23,59,59,999999),(0,2,29,12,34,56,789012),
        (1,1,1,0,0,0,1),(1900,3,1,0,0,0,0),(1970,1,1,0,0,0,0),
        (9999,12,31,23,59,59,999999),(10000,2,29,0,0,0,1),(10001,1,1,12,0,0,0)]
OFFSETS=(0,330,-480)
METHODS={"series":lambda s,z:pd.Series([s]).iloc[0],
         "index":lambda s,z:pd.DatetimeIndex([s])[0],
         "to_datetime":lambda s,z:pd.to_datetime([s])[0],
         "explicit_array":lambda s,z:pd.array([s],dtype=pd.DatetimeTZDtype(unit="us",tz=z))[0]}


def replay():
    counts=Counter()
    examples=[]
    groups=[]
    for off in OFFSETS:
        zone=timezone(timedelta(minutes=off))
        for row in FIELDS:
            year,month,day,hour,minute,second,us=row
            ys=f"-{abs(year):04d}" if year<0 else f"{year:04d}"
            local=f"{ys}-{month:02d}-{day:02d}T{hour:02d}:{minute:02d}:{second:02d}.{us:06d}"
            scalar=pd.Timestamp(np.datetime64(local,"us")).tz_localize(zone)
            want={"utc_us":utc_microseconds(row,off),"fields":list(row),"offset_minutes":off,"nanosecond":0}
            if observed_stamp(scalar)!=want:
                raise RuntimeError("scalar source did not match independent arithmetic")
            for name,method in METHODS.items():
                try:
                    actual=observed_stamp(method(scalar,zone))
                except (ValueError,OverflowError,TypeError) as exc:
                    status="refused";actual={"exception":type(exc).__name__}
                else:
                    status="matched" if actual==want else "changed"
                counts[(name,status)]+=1
                examples.append({"method":name,"expected":want,"actual":actual,"status":status})
        index=build_index(FIELDS,off)
        if not verify_index(index,FIELDS,off) or not verify_index(pd.Series(index),FIELDS,off):
            raise RuntimeError("index or Series handoff changed")
        groups.append({"offset_minutes":off,"rows":len(index),"index_match":True,"series_match":True})
    return {"pandas":pd.__version__,"numpy":np.__version__,
            "counts":[{"method":a,"status":b,"count":n} for (a,b),n in sorted(counts.items())],
            "fixed_offset_groups":groups,"observations":examples}

if __name__=="__main__":
    print(json.dumps(replay(),sort_keys=True,separators=(",",":")))
