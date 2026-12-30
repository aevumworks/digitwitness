"""Compare explicitly approved source and destination instants of scheduled steps."""
import argparse,csv,hashlib,io,json
from datetime import datetime,timezone
from pathlib import Path
from instant_receipt import MAX_BYTES,MAX_ROWS,STAMP,PIN,read

def stamp(value):
    if not isinstance(value,str) or not STAMP.fullmatch(value) or value.endswith('-00:00'):raise ValueError('explicit offset required')
    return datetime.fromisoformat(value).astimezone(timezone.utc)

def load(raw):
    if not 0<len(raw)<=MAX_BYTES:raise ValueError('bounded CSV required')
    c=csv.reader(io.StringIO(raw.decode('utf-8'),newline=''),strict=True)
    if next(c,None)!=['id','start','end']:raise ValueError('explicit paired step header required')
    rows={}
    for r in c:
        if len(r)!=3 or len(rows)>=MAX_ROWS or not 0<len(r[0])<=256 or r[0] in rows:raise ValueError('ambiguous step roster')
        a,b=stamp(r[1]),stamp(r[2])
        if b<=a:raise ValueError('positive step required')
        rows[r[0]]=(a,b)
    if not rows:raise ValueError('empty roster')
    return rows

def review(approved,observed,pin):
    h=hashlib.sha256(approved).hexdigest()
    if not isinstance(pin,str) or not PIN.fullmatch(pin) or h!=pin:raise ValueError('approval pin mismatch')
    a,b=load(approved),load(observed);common=a.keys()&b.keys()
    missing=len(a.keys()-b.keys());extra=len(b.keys()-a.keys())
    start=sum(a[k][0]!=b[k][0] for k in common);end=sum(a[k][1]!=b[k][1] for k in common)
    elapsed=sum(a[k][1]-a[k][0]!=b[k][1]-b[k][0] for k in common)
    return {'matched':not(missing or extra or start or end),'approved_sha256':h,'observed_sha256':hashlib.sha256(observed).hexdigest(),
            'approved_steps':len(a),'observed_steps':len(b),'missing':missing,'unexpected':extra,
            'changed_start':start,'changed_end':end,'changed_elapsed_duration':elapsed,
            'scope':'explicit_approved_start_end_instants_not_calendar_computation'}

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('approved',type=Path);p.add_argument('observed',type=Path);p.add_argument('--require-approved-sha256',required=True);a=p.parse_args()
    try:r=review(read(a.approved),read(a.observed),a.require_approved_sha256)
    except (OSError,ValueError,TypeError,OverflowError,csv.Error):p.exit(2,'calendar step evidence unavailable\n')
    print(json.dumps(r,sort_keys=True));return int(not r['matched'])
if __name__=='__main__':raise SystemExit(main())
