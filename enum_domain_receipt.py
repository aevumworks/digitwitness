"""Verify exact returned enum-domain identity separately from member labels."""
import argparse,hashlib,json
from pathlib import Path
from scalar_table_search import read


def roster(rows,*,approved):
    if type(rows) is not list or not (1 if approved else 0)<=len(rows)<=10000:raise ValueError('bounded observation roster')
    out={};order=[]
    for row in rows:
        if type(row) is not dict or set(row)!={'query_id','domain','member'}:raise ValueError('explicit query, domain, member')
        key=row['query_id'];d=row['domain'];m=row['member']
        def valid(s):return type(s) is str and 1<=len(s)<=256
        if not valid(key) or key in out:raise ValueError('distinct query IDs')
        if not (valid(d) and valid(m)) and not (not approved and d is None and m is None):raise ValueError('domain/member or explicit null result required')
        out[key]=(d,m);order.append(key)
    return order,out

def review(plan,actual):
    ao,a=roster(plan,approved=True);bo,b=roster(actual,approved=False)
    missing=[k for k in ao if k not in b];extra=[k for k in bo if k not in a];wrong=[]
    for k in ao:
        if k not in b:continue
        domain,member=a[k];got_domain,got_member=b[k]
        if (domain,member)!=(got_domain,got_member):wrong.append({'query_id':k,'domain_matches':domain==got_domain,'member_matches':member==got_member,'observed_domain':got_domain,'approved_domain':domain})
    return {'matched':ao==bo and not wrong,'query_order_matches':ao==bo,'missing':missing,'extra':extra,'wrong_results':wrong}

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('plan',type=Path);p.add_argument('actual',type=Path);p.add_argument('--plan-sha256',required=True);a=p.parse_args()
    try:
        raw,plan=read(a.plan)
        if hashlib.sha256(raw).hexdigest()!=a.plan_sha256:raise ValueError('approved pin')
        _,observed=read(a.actual);r=review(plan,observed)
    except (ValueError,TypeError,OSError,OverflowError,RecursionError):p.exit(2,'enum result evidence unavailable\n')
    print(json.dumps(r,sort_keys=True));return int(not r['matched'])
if __name__=='__main__':raise SystemExit(main())
