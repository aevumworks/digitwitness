"""Capture actual native window members via uniquely encoded small row sums."""
import hashlib
import json
from pathlib import Path
import sys
import pandas as pd
from pandas.api.indexers import VariableOffsetWindowIndexer
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from business_window_receipt import window_bounds

def encode(x):return (json.dumps(x,sort_keys=True,separators=(",",":"))+"\n").encode()
def capture():
    dates=["2020-01-09","2020-01-10","2020-01-11","2020-01-12","2020-01-13"]
    out={}
    for direction in ("ascending","descending"):
        selected=dates if direction=="ascending" else dates[::-1]
        ids=[f"row-{d}" for d in selected]
        for closed in ("left","right","both","neither"):
            plan={"schema":"business-window-plan-v1","days":1,"closed":closed,
                  "rows":[{"id":i,"date":d} for i,d in zip(ids,selected)]}
            pin=hashlib.sha256(encode(plan)).hexdigest()
            idx=pd.DatetimeIndex(selected)
            indexer=VariableOffsetWindowIndexer(index=idx,offset=pd.offsets.BusinessDay(1))
            sums=pd.Series([2**j for j in range(len(ids))],index=idx).rolling(indexer,closed=closed,min_periods=0).sum()
            native={i:[key for j,key in enumerate(ids) if int(s)&2**j] for i,s in zip(ids,sums)}
            expected={i:ids[a:b] for i,(a,b) in zip(ids,window_bounds(selected,1,closed))}
            out[f"{direction}-{closed}"]={"plan":plan,"native":{"schema":"business-window-observed-v1","plan_sha256":pin,"windows":native},
                    "corrected":{"schema":"business-window-observed-v1","plan_sha256":pin,"windows":expected}}
    return out
if __name__=="__main__":sys.stdout.buffer.write(encode(capture()))
