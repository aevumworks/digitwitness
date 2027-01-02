"""Exact linear UTC time-of-day median absolute deviation for a declared same-day roster."""
import argparse
from fractions import Fraction
import hashlib
import json
from pathlib import Path
import re
from wallclock_receipt import reject_pairs

DAY_US=86_400_000_000
PATTERN=re.compile(r"(\d{2}):(\d{2}):(\d{2})(?:\.(\d{1,6}))?(Z|[+-]\d{2}:\d{2})",re.ASCII)


def utc_us(label):
    if not isinstance(label,str):
        raise ValueError("expected time string")
    m=PATTERN.fullmatch(label)
    if m is None:
        raise ValueError("expected HH:MM:SS[.ffffff] plus numeric offset")
    h,minute,s=map(int,m.group(1,2,3))
    if h>23 or minute>59 or s>59:
        raise ValueError("invalid clock")
    offset=m[5]
    if offset=='Z':
        correction=0
    else:
        oh,om=map(int,offset[1:].split(':'))
        if oh>23 or om>59 or offset=='-00:00':
            raise ValueError("invalid or unknown offset")
        correction=(oh*60+om)*(-1 if offset[0]=='-' else 1)
    value=((h*60+minute)*60+s-correction*60)*1_000_000+int((m[4] or '').ljust(6,'0'))
    if not 0<=value<DAY_US:
        raise ValueError("UTC coordinate crosses assumed same-day boundary")
    return value


def median(values):
    seq=sorted(values)
    n=len(seq)
    if not n:
        raise ValueError("empty roster")
    return (Fraction(seq[(n-1)//2])+seq[n//2])/2


def mad(labels):
    if not isinstance(labels,list) or not labels or len(labels)>100_000:
        raise ValueError("expected bounded nonempty label roster")
    values=[utc_us(s) for s in labels]
    center=median(values)
    return median([abs(Fraction(x)-center) for x in values])


def review(labels, delivered):
    if type(delivered) is not int or delivered<0:
        raise ValueError("delivered_us must be nonnegative integer")
    expected=mad(labels)
    return {"accepted":delivered==expected,"expected_us":{"numerator":expected.numerator,"denominator":expected.denominator},
            "delivered_us":delivered,"roster_size":len(labels)}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('approved'); p.add_argument('delivered');p.add_argument('--require-approved-sha256',required=True)
    a=p.parse_args()
    try:
        for path in (a.approved,a.delivered):
            if Path(path).stat().st_size>16*1024*1024: raise ValueError('file size')
        raw=Path(a.approved).read_bytes()
        if hashlib.sha256(raw).hexdigest()!=a.require_approved_sha256: raise ValueError("pin")
        source=json.loads(raw,object_pairs_hook=reject_pairs)
        output=json.loads(Path(a.delivered).read_bytes(),object_pairs_hook=reject_pairs)
        if not isinstance(source,dict) or set(source)!={'labels'} or not isinstance(output,dict) or set(output)!={'mad_us'}:
            raise ValueError("schema")
        result=review(source['labels'],output['mad_us'])
    except (OSError,ValueError,TypeError,OverflowError):
        print(json.dumps({'status':'unavailable'}));return 2
    print(json.dumps(result,sort_keys=True));return int(not result['accepted'])

if __name__=='__main__':raise SystemExit(main())
