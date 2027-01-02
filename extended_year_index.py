"""Exact fixed-offset microsecond DatetimeIndex construction for extended years."""

DAY=86_400_000_000
MONTHS=(31,28,31,30,31,30,31,31,30,31,30,31)


def leap(year):
    return year%4==0 and (year%100!=0 or year%400==0)


def before(year):
    y=year-1
    return 365*y+y//4-y//100+y//400


def utc_microseconds(fields,offset_minutes):
    """Seven local civil fields in the proleptic Gregorian calendar."""
    if (not isinstance(fields,(list,tuple)) or len(fields)!=7 or
            any(type(x) is not int for x in fields) or
            type(offset_minutes)is not int or not -1439<=offset_minutes<=1439):
        raise ValueError("seven integer civil fields and explicit minute offset required")
    year,month,day,hour,minute,second,microsecond=fields
    if not -100000<=year<=100000 or not 1<=month<=12:
        raise ValueError("bounded extended year/month required")
    lengths=list(MONTHS);lengths[1]+=int(leap(year))
    if (not 1<=day<=lengths[month-1] or not 0<=hour<24 or not 0<=minute<60
            or not 0<=second<60 or not 0<=microsecond<1000000):
        raise ValueError("invalid civil date/time")
    days=before(year)-before(1970)+sum(lengths[:month-1])+day-1
    return days*DAY+((hour*60+minute-offset_minutes)*60+second)*1000000+microsecond


def observed_stamp(stamp):
    """Read the actual native scalar rather than a display string."""
    import numpy as np
    if stamp.tzinfo is None:
        raise ValueError("aware native timestamp required")
    offset=stamp.utcoffset()
    offset_us=(offset.days*86400+offset.seconds)*1000000+offset.microseconds
    if offset_us%60000000:
        raise ValueError("subminute offset unsupported")
    return {
        "utc_us":int(stamp.asm8.astype(np.dtype("datetime64[us]")).astype("int64")),
        "fields":[int(getattr(stamp,k)) for k in
                  ("year","month","day","hour","minute","second","microsecond")],
        "offset_minutes":offset_us//60000000,
        "nanosecond":int(stamp.nanosecond),
    }


def verify_index(index,fields,offset_minutes):
    if len(index)!=len(fields):
        return False
    for stamp,row in zip(index,fields):
        expected={"utc_us":utc_microseconds(row,offset_minutes),"fields":list(row),
                  "offset_minutes":offset_minutes,"nanosecond":0}
        if observed_stamp(stamp)!=expected:
            return False
    return True


def build_index(fields,offset_minutes):
    """Construct one homogeneous fixed-offset index without scalar boxing.

    Bounded to 1,000,000 nonmissing rows, microseconds, explicit integer
    offset and years -100000..100000. No named-zone/DST or leap seconds.
    """
    import pandas as pd
    import numpy as np
    from datetime import timezone,timedelta
    if (not isinstance(fields,(tuple,list)) or not 1<=len(fields)<=1000000):
        raise ValueError("bounded nonempty civil row roster required")
    ticks=[utc_microseconds(row,offset_minutes) for row in fields]
    zone=timezone(timedelta(minutes=offset_minutes))
    result=pd.DatetimeIndex(np.asarray(ticks,dtype="int64").view("datetime64[us]")).tz_localize("UTC").tz_convert(zone)
    if not verify_index(result,fields,offset_minutes):
        raise RuntimeError("native index did not preserve the approved civil timestamps")
    return result
