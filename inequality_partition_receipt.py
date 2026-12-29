"""Exact SEMI/ANTI partition for one monotone integer inequality, SQL nulls."""
from collections import Counter
import operator
OPS={'<':operator.lt,'<=':operator.le,'>':operator.gt,'>=':operator.ge}
MAX_ROWS=100000


def expected(plan):
    if type(plan) is not dict or set(plan)!={'left','right','op'} or type(plan['op']) is not str or plan['op'] not in OPS:
        raise ValueError('explicit single inequality')
    left,right=plan['left'],plan['right']
    def integer(v):return v is None or (type(v) is int and -2**63<=v<2**63)
    if type(left) is not list or len(left)>MAX_ROWS or type(right) is not list or len(right)>MAX_ROWS or any(not integer(v) for v in right):
        raise ValueError('bounded integer/null inputs')
    seen=set()
    for row in left:
        if type(row) is not dict or set(row)!={'id','value'} or type(row['id']) is not str or not 1<=len(row['id'])<=256 or row['id'] in seen or not integer(row['value']):raise ValueError('unique left identity and integer/null value')
        seen.add(row['id'])
    values=(v for v in right if v is not None)
    bound=(max if plan['op'] in ('<','<=') else min)(values,default=None)
    semi=[];anti=[];op=OPS[plan['op']]
    for row in left:
        matched=bound is not None and row['value'] is not None and op(row['value'],bound)
        (semi if matched else anti).append(row['id'])
    return {'semi':semi,'anti':anti}


def review(plan,observed):
    want=expected(plan)
    if type(observed) is not dict or set(observed)!=set(want):raise ValueError('both partition members required')
    out={}
    for k in ('semi','anti'):
        got=observed[k]
        if type(got) is not list or len(got)>MAX_ROWS or any(type(x) is not str or not 1<=len(x)<=256 for x in got):raise ValueError('bounded observed identity roster')
        a,b=Counter(want[k]),Counter(got)
        out[k]={'matched':a==b,'expected_rows':len(want[k]),'observed_rows':len(got),'missing':sum((a-b).values()),'extra':sum((b-a).values()),'duplicates':len(got)-len(b)}
    return {'matched':all(x['matched'] for x in out.values()),'partitions':out}
