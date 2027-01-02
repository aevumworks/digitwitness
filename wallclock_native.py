"""Bounded native DuckDB replay; independently derive approved offsets using IANA zoneinfo."""
from datetime import datetime
import json
from zoneinfo import ZoneInfo
import duckdb
from wallclock_receipt import review_one

ZONES = ['UTC','Asia/Kolkata','Asia/Kathmandu','America/New_York','Australia/Adelaide','Pacific/Auckland']
TIMES = ['2024-01-01T00:00:00Z','2024-03-10T06:59:59Z','2024-03-10T07:00:00Z',
         '2024-11-03T05:30:00Z','2024-11-03T06:30:00Z','2024-12-31T23:59:59Z']
FORMAT = '%Y-%m-%d %H:%M:%S %z'
c = duckdb.connect()
types=['TIMESTAMPTZ'] + (['TIMESTAMPTZ_NS'] if duckdb.__version__ == '2.0.1' else [])
results=[]
for zone in ZONES:
    c.execute("SET TimeZone=?", [zone])
    for t in TIMES:
        local=datetime.fromisoformat(t[:-1]+'+00:00').astimezone(ZoneInfo(zone))
        offset=int(local.utcoffset().total_seconds()//60)
        for kind in types:
            # kind is selected from the fixed type roster, not user input
            data_first, format_first=c.execute(f"SELECT strftime(?::{kind}, ?), strftime(?, ?::{kind})", [t,FORMAT,FORMAT,t]).fetchone()
            for order,label in [('data_first',data_first),('format_first',format_first)]:
                results.append({'zone':zone,'utc':t,'type':kind,'order':order,'label':label,**review_one(t,offset,label)})
c.close()
summary = {'duckdb':duckdb.__version__,'rows':[[r[k] for k in ('zone','utc','type','order','label','expected_offset_minutes','accepted','instant_preserved')] for r in results],
           'columns':['zone','utc','type','order','label','expected_offset_minutes','accepted','instant_preserved']}
print(json.dumps(summary,sort_keys=True,separators=(',',':')))
