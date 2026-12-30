"""Actual pandas day-offset semantics across calendar transitions with explicit approvals."""
import csv,hashlib,io,json
from datetime import timedelta
from zoneinfo import ZoneInfo
import pandas as pd
from calendar_step_receipt import review,stamp

FIXTURES=[
 ('ny_spring','America/New_York','2025-03-09T00:00:00-05:00','2025-03-10T00:00:00-04:00'),
 ('ny_fall','America/New_York','2025-11-02T00:00:00-04:00','2025-11-03T00:00:00-05:00'),
 ('berlin_spring','Europe/Berlin','2025-03-30T00:00:00+01:00','2025-03-31T00:00:00+02:00'),
 ('berlin_fall','Europe/Berlin','2025-10-26T00:00:00+02:00','2025-10-27T00:00:00+01:00'),
 ('lord_howe_spring','Australia/Lord_Howe','2025-10-05T00:00:00+10:30','2025-10-06T00:00:00+11:00'),
 ('lord_howe_fall','Australia/Lord_Howe','2025-04-06T00:00:00+11:00','2025-04-07T00:00:00+10:30'),
 ('ordinary','America/New_York','2025-06-01T00:00:00-04:00','2025-06-02T00:00:00-04:00'),
]
def record(rows):
    f=io.StringIO(newline='');w=csv.writer(f,lineterminator='\n');w.writerow(['id','start','end']);w.writerows(rows);return f.getvalue().encode()
def check(want,got):
    return review(want,got,hashlib.sha256(want).hexdigest())
def run():
    rows=[]
    for name,zone,start,calendar_end in FIXTURES:
        t=pd.Timestamp(start).tz_convert(ZoneInfo(zone))
        if t.isoformat()!=start:raise ValueError('timezone fixture disagrees with native start')
        fixed_end=(stamp(start)+timedelta(hours=24)).isoformat()
        cal=record([(name,start,calendar_end)]);fixed=record([(name,start,fixed_end)])
        results=[('Day',t+pd.offsets.Day(1)),('DateOffset',t+pd.DateOffset(days=1)),
                 ('Timedelta24h',t+pd.Timedelta(hours=24)),('Hour24',t+pd.offsets.Hour(24)),
                 ('date_range_D',pd.date_range(start=t,periods=2,freq='D')[1])]
        for method,out in results:
            got=record([(name,t.isoformat(),out.isoformat())]);a=check(cal,got);b=check(fixed,got)
            rows.append({'case':name,'method':method,'start':start,'observed_end':out.isoformat(),'calendar_end':calendar_end,'fixed_end_utc':fixed_end,'elapsed_seconds':int((stamp(out.isoformat())-stamp(start)).total_seconds()),'calendar_match':a['matched'],'fixed_match':b['matched']})
    return {'pandas':pd.__version__,'cases':rows}
if __name__=='__main__':print(json.dumps(run(),sort_keys=True,indent=2))
