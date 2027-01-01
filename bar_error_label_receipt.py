"""Verify explicit bar-label anchors independently of error-artist ordering."""
import argparse,json,math,hashlib
from pathlib import Path

def scalar(v):
    if type(v) not in (int,float) or not math.isfinite(v) or abs(v)>1e12:raise ValueError('bounded finite coordinate required')
    return float(v)

def expected_anchors(plan):
    if type(plan) is not dict or set(plan)!={'orientation','bars'} or plan['orientation'] not in ('vertical','horizontal'):raise ValueError('orientation required')
    bars=plan['bars']
    if type(bars) is not list or not 1<=len(bars)<=10000:raise ValueError('bounded bar roster')
    expected=[];centers=set()
    for bar in bars:
        if type(bar) is not dict or set(bar)!={'center','base','value','error'}:raise ValueError('explicit bar geometry required')
        center,base,value=[scalar(bar[k]) for k in ('center','base','value')]
        if center in centers or value==0:raise ValueError('distinct center and nonzero bar length required')
        centers.add(center);edge=base+value;err=bar['error']
        if err is not None:
            if type(err) is not list or len(err)!=2:raise ValueError('lower and upper error required')
            low,high=map(scalar,err)
            if min(low,high)<0:raise ValueError('nonnegative error required')
            edge+=high if value>0 else -low
        expected.append([center,edge] if plan['orientation']=='vertical' else [edge,center])
    return expected

def review(plan,observed):
    expected=expected_anchors(plan)
    if type(observed) is not list or len(observed)>10000 or any(type(p) is not list or len(p)!=2 for p in observed):raise ValueError('ordered coordinate roster required')
    actual=[list(map(scalar,p)) for p in observed]
    bad=[i for i,(a,b) in enumerate(zip(expected,actual)) if any(not math.isclose(x,y,rel_tol=0,abs_tol=1e-9) for x,y in zip(a,b))]
    return {'accepted':not bad and len(actual)==len(expected),'expected_labels':len(expected),'observed_labels':len(actual),
            'different_positions':bad,'missing':max(0,len(expected)-len(actual)),'extra':max(0,len(actual)-len(expected))}

def read(path):
    with Path(path).open('rb') as f:raw=f.read(4*1024*1024+1)
    if len(raw)>4*1024*1024:raise ValueError('file budget')
    return raw

def unique(pairs):
    result={}
    for k,v in pairs:
        if k in result:raise ValueError('duplicate field')
        result[k]=v
    return result

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('plan');p.add_argument('anchors');p.add_argument('--plan-sha256',required=True);a=p.parse_args()
    try:
        raw=read(a.plan)
        if hashlib.sha256(raw).hexdigest()!=a.plan_sha256:raise ValueError('plan digest')
        r=review(json.loads(raw,object_pairs_hook=unique),json.loads(read(a.anchors),object_pairs_hook=unique))
    except (OSError,ValueError,TypeError,OverflowError,RecursionError):print(json.dumps({'status':'unavailable'}));return 2
    print(json.dumps(r,sort_keys=True));return int(not r['accepted'])
if __name__=='__main__':raise SystemExit(main())
