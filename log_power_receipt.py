"""Exact lower/upper integer-base powers enclosing positive binary64 input."""
import argparse,hashlib,json,math
from pathlib import Path
from scalar_table_search import read


def hexfloat(token):
    if type(token) is not str or not 1<=len(token)<=32:raise ValueError('canonical binary64 hex required')
    v=float.fromhex(token)
    if not math.isfinite(v) or v.hex()!=token:raise ValueError('canonical finite binary64 hex required')
    return v

def reference(plan):
    if type(plan) is not dict or set(plan)!={'base','x_hex'}:raise ValueError('explicit base and binary64 x')
    base=plan['base'];x=hexfloat(plan['x_hex'])
    if type(base) is not int or not 2<=base<=16 or not 1<=x<=2**48:raise ValueError('bounded positive integer-base domain')
    num,den=x.as_integer_ratio();lower=1;e=0
    while lower*base*den<=num:lower*=base;e+=1
    upper=lower if lower*den==num else lower*base
    return {'lower':lower,'upper':upper,'lower_exponent':e,'upper_exponent':e+(upper!=lower)}

def review(plan,observed):
    want=reference(plan)
    if type(observed) is not dict or set(observed)!={'lower_hex','upper_hex'}:raise ValueError('explicit boundary outputs required')
    vals={k:hexfloat(observed[k+'_hex']) if observed[k+'_hex'] is not None else None for k in ('lower','upper')}
    lower_ok=vals['lower']==want['lower'];upper_ok=vals['upper']==want['upper']
    return {**want,'matched':lower_ok and upper_ok,'lower_matches':lower_ok,'upper_matches':upper_ok}

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('plan',type=Path);p.add_argument('actual',type=Path);p.add_argument('--plan-sha256',required=True);a=p.parse_args()
    try:
        raw,plan=read(a.plan)
        if hashlib.sha256(raw).hexdigest()!=a.plan_sha256:raise ValueError('plan pin')
        _,obs=read(a.actual);r=review(plan,obs)
    except (ValueError,TypeError,OSError,OverflowError,RecursionError):p.exit(2,'log-power evidence unavailable\n')
    print(json.dumps(r,sort_keys=True));return int(not r['matched'])
if __name__=='__main__':raise SystemExit(main())
