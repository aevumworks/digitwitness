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
