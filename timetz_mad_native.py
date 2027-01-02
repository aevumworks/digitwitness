"""Actual DuckDB native TIME/TIMETZ dispersions over invented same-day clocks."""
import json
import duckdb
from timetz_mad_receipt import mad,review

def label(value, minutes):
    z=value+minutes*60*1_000_000
    assert 0<=z<86_400_000_000
    s,us=divmod(z,1_000_000);h,s=divmod(s,3600);m,s=divmod(s,60)
    off=abs(minutes)
    return f'{h:02d}:{m:02d}:{s:02d}.{us:06d}'+('+' if minutes>=0 else '-')+f'{off//60:02d}:{off%60:02d}'

def microseconds(delta):
    return (delta.days*86400+delta.seconds)*1_000_000+delta.microseconds

c=duckdb.connect()
records=[]
shapes=[[0,3600_000_000,10800_000_000],[0,4,8],[0,4,12,40],
        [0,0,4,12,100],[0,4,8,12,16,20],[0,0,0,0,0]]
patterns=[[0]*6,[60]*6,[-300]*6,[345]*6,[0,60,120,-90,345,-300],[-300,345,0,60,-90,120]]
for i,shape in enumerate(shapes):
    for j,pattern in enumerate(patterns):
        labels=[label(9*3600_000_000+value,pattern[k]) for k,value in enumerate(shape)]
        assert len(labels)==len(shape)
        expected=mad(labels)
        assert expected.denominator==1
        query="WITH q AS (SELECT mad(t) AS raw, mad(CAST(timezone('UTC', t) AS TIME)) AS norm FROM (VALUES "+','.join(['(?::TIMETZ)']*len(labels))+") v(t)) SELECT raw,norm,date_part('year',raw),date_part('month',raw),date_part('year',norm),date_part('month',norm) FROM q"
        raw,normalized,*calendar_parts=c.execute(query,labels).fetchone()
        assert calendar_parts==[0,0,0,0]
        direct=microseconds(raw); norm=microseconds(normalized)
        records.append([i,j,expected.numerator,direct,norm,review(labels,direct)['accepted'],review(labels,norm)['accepted']])
c.close()
print(json.dumps({'duckdb':duckdb.__version__,'columns':['shape','offsets','expected_us','raw_us','normalized_us','raw_accept','normalized_accept'],'records':records},separators=(',',':'),sort_keys=True))
