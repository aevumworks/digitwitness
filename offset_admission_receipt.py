"""Admit a literal known-offset timestamp before a permissive parser normalizes it."""
import re,hashlib
from datetime import datetime,timezone,timedelta

# Explicitly supported colon or compact offset; no numeric epoch, local time,
# unknown -00:00, leap second, Unicode digits, or fractional truncation.
STAMP=re.compile(r'(?P<date>[0-9]{4}-[0-9]{2}-[0-9]{2})T(?P<time>[0-9]{2}:[0-9]{2}:[0-9]{2})(?P<fraction>\.[0-9]{1,6})?(?P<offset>Z|(?P<sign>[+-])(?P<h>[0-9]{2}):?(?P<m>[0-9]{2}))\Z')


def admit(raw):
    if type(raw) is not str or len(raw)>40:raise ValueError('literal bounded timestamp')
    match=STAMP.fullmatch(raw)
    if match is None:raise ValueError('explicit known offset with seconds')
    x=match.groupdict();offset=0
    if x['offset']!='Z':
        h,m=int(x['h']),int(x['m'])
        if h>23 or m>59 or (x['sign']=='-' and h==m==0):raise ValueError('offset component or unknown offset')
        offset=(60*h+m)*(-1 if x['sign']=='-' else 1)
    # Calendar and time validation is independent of timezone parsing.
    y,mo,d=map(int,x['date'].split('-'));hh,mm,ss=map(int,x['time'].split(':'));us=int((x['fraction'] or '.0')[1:].ljust(6,'0'))
    value=datetime(y,mo,d,hh,mm,ss,us,tzinfo=timezone(timedelta(minutes=offset)))
    return {'source_sha256':hashlib.sha256(raw.encode('ascii')).hexdigest(),'offset_minutes':offset,'utc':value.astimezone(timezone.utc).isoformat()}


def review(raw,observed):
    expected=admit(raw)
    if type(observed) is not dict or set(observed)!=set(expected) or type(observed['offset_minutes']) is not int or type(observed['utc']) is not str or type(observed['source_sha256']) is not str:
        raise ValueError('explicit exact source/offset/instant receipt')
    return {'matched':expected==observed,'source_matches':expected['source_sha256']==observed['source_sha256'],'offset_matches':expected['offset_minutes']==observed['offset_minutes'],'instant_matches':expected['utc']==observed['utc']}


def verify_batch(approved,observed,pin):
    import json
    if type(approved) is not bytes or hashlib.sha256(approved).hexdigest()!=pin:raise ValueError('approved plan digest')
    def unique(pairs):
        out={}
        for k,v in pairs:
            if k in out:raise ValueError('duplicate JSON key')
            out[k]=v
        return out
    def invalid(_):raise ValueError('nonfinite JSON')
    def parse(raw):
        if type(raw) is not bytes or not 1<=len(raw)<=8*1024*1024:raise ValueError('bounded JSON')
        return json.loads(raw.decode('utf8'),object_pairs_hook=unique,parse_constant=invalid)
    plan,got=parse(approved),parse(observed)
    if type(plan) is not dict or set(plan)!={'events'} or type(got) is not dict or set(got)!={'plan_sha256','events'} or got['plan_sha256']!=pin:
        raise ValueError('explicit plan and bound observation')
    def index(rows,source):
        if type(rows) is not list or len(rows)>50000 or (source and not rows):raise ValueError('bounded event roster')
        out={}
        for row in rows:
            keys={'id','literal'} if source else {'id','source_sha256','offset_minutes','utc'}
            if type(row) is not dict or set(row)!=keys or type(row['id']) is not str or not 1<=len(row['id'])<=256 or row['id'] in out:raise ValueError('unique event ID')
            if source:out[row['id']]=admit(row['literal'])
            else:
                if type(row['source_sha256']) is not str or not re.fullmatch('[0-9a-f]{64}',row['source_sha256']) or type(row['offset_minutes']) is not int or not -1439<=row['offset_minutes']<=1439 or type(row['utc']) is not str or not 1<=len(row['utc'])<=40:raise ValueError('literal observed receipt')
                out[row['id']]={k:row[k] for k in ('source_sha256','offset_minutes','utc')}
        return out
    a,b=index(plan['events'],True),index(got['events'],False);common=a.keys()&b.keys()
    return {'matched':a==b,'expected_events':len(a),'observed_events':len(b),'missing':len(a.keys()-b.keys()),'unexpected':len(b.keys()-a.keys()),'wrong_source':sum(a[k]['source_sha256']!=b[k]['source_sha256'] for k in common),'wrong_offset':sum(a[k]['offset_minutes']!=b[k]['offset_minutes'] for k in common),'wrong_instant':sum(a[k]['utc']!=b[k]['utc'] for k in common),'plan_sha256':pin,'observed_sha256':hashlib.sha256(observed).hexdigest()}


def main():
    import argparse,json
    from pathlib import Path
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('approved',type=Path);p.add_argument('observed',type=Path);p.add_argument('--require-plan-sha256',required=True);a=p.parse_args()
    def read(path):
        with path.open('rb') as f:return f.read(8*1024*1024+1)
    try:result=verify_batch(read(a.approved),read(a.observed),a.require_plan_sha256)
    except (OSError,ValueError,RecursionError,OverflowError):p.exit(2,'timestamp evidence unavailable\n')
    print(json.dumps(result,sort_keys=True));return int(not result['matched'])
if __name__=='__main__':raise SystemExit(main())
