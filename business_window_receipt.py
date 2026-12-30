"""Explicit traversal-relative, weekday-only daily rolling window membership.

Supports unique, strictly ordered ISO calendar dates (no timezone or custom
holidays), positive BusinessDay offsets and all four explicit closure modes.
Weekends can appear as observations but do not contribute to offset stepping.
"""
from bisect import bisect_left,bisect_right
from datetime import date,timedelta

MODES={"left","right","both","neither"}

def parse_dates(values):
    if type(values) not in (tuple,list) or not 1<=len(values)<=100000:
        raise ValueError("expected bounded nonempty date sequence")
    dates=[]
    for value in values:
        if type(value) is not str:raise ValueError("expected ISO calendar date")
        d=date.fromisoformat(value)
        if d.isoformat()!=value:raise ValueError("expected canonical ISO date")
        dates.append(d)
    sign=1 if len(dates)==1 or dates[-1]>dates[0] else -1
    keys=[sign*d.toordinal() for d in dates]
    if any(a>=b for a,b in zip(keys,keys[1:])):
        raise ValueError("strictly monotone unique dates required")
    return dates,sign,keys

def shift(d,n):
    if not n:return d
    sign=1 if n>0 else -1
    todo=abs(n)
    weekday=d.weekday()
    # A weekend start consumes its first step on the next weekday in
    # the requested direction. From any weekday, five steps span seven
    # calendar days. Only the remaining partial week can cross a weekend.
    if weekday>=5:
        d+=timedelta(days=7-weekday if sign>0 else 4-weekday)
        todo-=1
        weekday=d.weekday()
    weeks,remainder=divmod(todo,5)
    crossed=(weekday+remainder>=5 if sign>0 else weekday-remainder<0)
    return d+timedelta(days=sign*(7*weeks+remainder+2*int(crossed)))

def window_bounds(values,days,closed):
    if type(days) is not int or not 1<=days<=366 or type(closed) is not str or closed not in MODES:
        raise ValueError("explicit closure and positive bounded weekday offset required")
    dates,sign,keys=parse_dates(values)
    left=closed in {"left","both"}
    right=closed in {"right","both"}
    result=[]
    for i,d in enumerate(dates):
        far=sign*shift(d,-sign*days).toordinal()
        stop=i+int(right)
        start=(bisect_left if left else bisect_right)(keys,far,0,stop)
        result.append((start,stop))
    return result
