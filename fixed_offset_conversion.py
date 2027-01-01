"""Explicit second/millisecond/microsecond Arrow fixed-offset conversion."""
import datetime as dt
import re
from functools import lru_cache

PATTERN=re.compile(r"([+-])([0-9]{2}):([0-9]{2})",re.ASCII)

@lru_cache(maxsize=128)
def zone(name):
    m=PATTERN.fullmatch(name) if isinstance(name,str) else None
    if m is None:raise ValueError("explicit fixed offset required")
    hours,minutes=int(m[2]),int(m[3])
    if hours>23 or minutes>59:raise ValueError("invalid timezone offset")
    return dt.timezone(dt.timedelta(minutes=(hours*60+minutes)*(1 if m[1]=="+" else -1)))

def iter_fixed_offset(array,chunk_size=4096):
    import pyarrow as pa
    if not isinstance(array,(pa.Array,pa.ChunkedArray)) or not pa.types.is_timestamp(array.type):
        raise ValueError("Arrow timestamp array required")
    typ=array.type
    if typ.unit not in ("s","ms","us"):
        raise ValueError("nanosecond timestamps are intentionally unsupported")
    tz=zone(typ.tz)
    if type(chunk_size)!=int or not 1<=chunk_size<=1_000_000:
        raise ValueError("positive bounded chunk size required")
    # Timestamp integers are UTC ticks; changing zone representation only.
    for start in range(0,len(array),chunk_size):
        utc=array.slice(start,chunk_size).cast(pa.timestamp(typ.unit,tz="UTC")).to_pylist()
        for value in utc:
            yield None if value is None else value.astimezone(tz)

def convert(array,chunk_size=4096):
    return list(iter_fixed_offset(array,chunk_size))
