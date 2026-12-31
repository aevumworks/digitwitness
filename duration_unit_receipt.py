"""Exact binary64 receipt for ordinary microsecond durations delivered as JSON."""
import argparse
from decimal import Decimal
from fractions import Fraction
import hashlib
import json
import math
from pathlib import Path

MAX_US=365*86400*1_000_000
MAX_ROWS=10000
MAX_BYTES=4*1024*1024
DIVISORS={"seconds":1000000,"milliseconds":1000}

def json_object(pairs):
    d={}
    for k,v in pairs:
        if k in d:raise ValueError("duplicate object member")
        d[k]=v
    return d

def parse(raw):
    def invalid(_):raise ValueError("nonfinite JSON")
    return json.loads(raw,parse_float=Decimal,parse_constant=invalid,object_pairs_hook=json_object)

def roster(rows,field):
    if type(rows) is not list or len(rows)>MAX_ROWS:raise ValueError("bounded rows required")
    keys=set()
    output=[]
    for row in rows:
        if type(row) is not dict or set(row)!={"id",field}:raise ValueError("unexpected row")
        key=row["id"];value=row[field]
        if type(key) is not str or not key or len(key)>256 or key in keys:raise ValueError("unique literal ID required")
        if field=="microseconds":
            if type(value) is not int or abs(value)>MAX_US:raise ValueError("bounded integer microseconds required")
        else:
            if type(value) not in (int,Decimal) or (type(value) is Decimal and not value.is_finite()):
                raise ValueError("finite numeric JSON duration required")
            try:value=float(value)
            except (ValueError,OverflowError):raise ValueError("numeric value out of scope") from None
            if not math.isfinite(value):raise ValueError("numeric value out of scope")
        keys.add(key);output.append((key,value))
    return output

def review(approved,received):
    if type(approved) is not dict or set(approved)!={"unit","rows"} or approved["unit"] not in DIVISORS:
        raise ValueError("explicit approved unit required")
    if type(received) is not dict or set(received)!={"rows"}:raise ValueError("received rows required")
    a=roster(approved["rows"],"microseconds");b=roster(received["rows"],"duration")
    table=dict(b);divisor=DIVISORS[approved["unit"]]
    missing=[k for k,_ in a if k not in table];approvedkeys={k for k,_ in a}
    extra=[k for k,_ in b if k not in approvedkeys]
    different=[]
    for key,us in a:
        # Fraction avoids a preliminary lossy float conversion of the numerator.
        expected=float(Fraction(us,divisor))
        if key in table and table[key]!=expected:different.append(key)
    order=[k for k,_ in a]==[k for k,_ in b]
    return {"unit":approved["unit"],"missing":missing,"extra":extra,"different":different,
            "order_matches":order,"matched":order and not different}

def bounded(p):
    with Path(p).open("rb") as f:raw=f.read(MAX_BYTES+1)
    if len(raw)>MAX_BYTES:raise ValueError("byte cap exceeded")
    return raw

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("approved",type=Path);p.add_argument("received",type=Path)
    p.add_argument("--require-approved-sha256",required=True);a=p.parse_args(argv)
    try:
        raw=bounded(a.approved)
        if hashlib.sha256(raw).hexdigest()!=a.require_approved_sha256:raise ValueError("approval bytes mismatch")
        result=review(parse(raw),parse(bounded(a.received)))
    except Exception as exc:
        print(json.dumps({"status":"unavailable","reason":type(exc).__name__}));return 2
    print(json.dumps(result,sort_keys=True));return 0 if result["matched"] else 1
if __name__=="__main__":raise SystemExit(main())
