"""Real pandas rolling membership versus an independent calendar oracle."""
import itertools
import json
import random
import sys
from datetime import date,timedelta
from pathlib import Path
import pandas as pd
from pandas.api.indexers import VariableOffsetWindowIndexer
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from business_window_receipt import window_bounds

DAY=timedelta(days=1)
BASE=date(2020,1,6)

def oracle(dates,n,closed):
    direction=1 if dates[-1]>dates[0] else -1
    # Independently enumerate a calendar outside each endpoint; we do not
    # use pandas offsets, tested shift(), or the candidate binary search.
    result=[]
    for i,d in enumerate(dates):
        calendar=[d-direction*DAY*k for k in range(1,4*n+5)]
        weekdays=[p for p in calendar if p.weekday() in range(5)]
        boundary=weekdays[n-1]
        members=[]
        for j,p in enumerate(dates[:i+1]):
            if p==d and closed in ("left","neither"):continue
            if p==boundary:
                if closed in ("left","both"):members.append(j)
            elif (p-boundary).days*direction>0:
                members.append(j)
        result.append(sum(2**j for j in members))
    return result

def observe():
    rng=random.Random(73387)
    date_sets=[list(range(3)),list(range(14)),list(range(0,14,2))]
    # Deterministic sparse calendars, including gaps and weekend observations.
    for size in (3,5,8,12):
        for _ in range(12):date_sets.append(sorted(rng.sample(range(18),size)))
    counts={}
    for direction,n,closed in itertools.product(("ascending","descending"),(1,2,3),("left","right","both","neither")):
        statistics=dict(windows=0,native_wrong=0,candidate_wrong=0,series=0,series_wrong=0)
        for offsets in date_sets:
            dates=[BASE+DAY*j for j in offsets]
            if direction=="descending":dates.reverse()
            idx=pd.DatetimeIndex(dates)
            w=VariableOffsetWindowIndexer(index=idx,offset=pd.offsets.BusinessDay(n))
            native=pd.Series([2**j for j in range(len(dates))],index=idx).rolling(w,closed=closed,min_periods=0).sum().tolist()
            expected=oracle(dates,n,closed)
            bounds=window_bounds([d.isoformat() for d in dates],n,closed)
            candidate=[sum(2**j for j in range(a,b)) for a,b in bounds]
            statistics["series"]+=1
            statistics["windows"]+=len(dates)
            wrong=sum(a!=b for a,b in zip(native,expected))
            statistics["native_wrong"]+=wrong
            statistics["series_wrong"]+=bool(wrong)
            statistics["candidate_wrong"]+=sum(a!=b for a,b in zip(candidate,expected))
        counts[f"{direction}/{n}/{closed}"]=statistics
    return {"pandas":pd.__version__,"cases":counts}

if __name__=="__main__":print(json.dumps(observe(),sort_keys=True,indent=2))
