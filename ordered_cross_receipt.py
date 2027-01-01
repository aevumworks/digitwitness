"""Evaluate a cross product in an explicitly ordered three-component basis."""
import argparse,hashlib,json
from pathlib import Path

def validate(plan):
    if type(plan) is not dict or set(plan)!={'basis','left','right','missing'} or plan['missing']!='zero':raise ValueError('explicit basis and zero-fill policy required')
    basis=plan['basis']
    if type(basis) is not list or len(basis)!=3 or any(type(x) is not str or not x or len(x)>128 for x in basis) or len(set(basis))!=3:raise ValueError('three distinct ordered labels required')
    for side in ('left','right'):
        v=plan[side]
        if type(v) is not dict or not 2<=len(v)<=3 or not set(v)<=set(basis) or any(type(x) is not int or abs(x)>10**9 for x in v.values()):raise ValueError('bounded exact integer vector required')
    return basis

def expected(plan):
    basis=validate(plan)
    a,b=([plan[k].get(c,0) for c in basis] for k in ('left','right'))
    cross=[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]]
    return dict(zip(basis,cross))

def review(plan,observed):
    wanted=expected(plan)
    if type(observed) is not dict or len(observed)>3 or any(type(k) is not str or type(v) is not int for k,v in observed.items()):raise ValueError('explicit integer component mapping required')
    differences=[k for k in wanted if k in observed and observed[k]!=wanted[k]]
    return {'accepted':observed==wanted,'expected':wanted,'different_components':differences,
            'missing_components':[k for k in wanted if k not in observed],'extra_components':sorted(set(observed)-set(wanted))}

def cross_on_basis(left,right,dim,basis,*,missing):
    """Use xarray on the declared basis, with explicit zero-fill for omitted components."""
    import xarray as xr
    def project(v):
        if not isinstance(v,xr.DataArray) or v.dims!=(dim,) or dim not in v.coords or v.coords[dim].dims!=(dim,) or v.dtype.kind not in ('i','u'):raise ValueError('explicit one-dimensional integer component vector required')
        names=v.coords[dim].values.tolist()
        if any(type(n) is not str for n in names) or len(set(names))!=len(names):raise ValueError('ambiguous component labels')
        return dict(zip(names,[int(n) for n in v.values.tolist()]))
    plan={'basis':basis,'left':project(left),'right':project(right),'missing':missing}
    validate(plan)
    # Convert to signed int64 before the actual vector operation; bounds
    # validated above guarantee exact products and differences fit int64.
    a,b=(v.astype('int64').reindex({dim:basis},fill_value=0) for v in (left,right))
    result=xr.cross(a,b,dim=dim)
    if result.dims!=(dim,) or result.coords[dim].values.tolist()!=basis:raise ValueError('native output basis differs')
    if not review(plan,dict(zip(basis,[int(v) for v in result.values.tolist()])))['accepted']:raise ValueError('native cross product failed independent reference')
    return result

def bounded(path):
    with Path(path).open('rb') as f:raw=f.read(65537)
    if len(raw)>65536:raise ValueError('file size budget')
    return raw

def unique(pairs):
    out={}
    for k,v in pairs:
        if k in out:raise ValueError('duplicate label')
        out[k]=v
    return out

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('plan');p.add_argument('output');p.add_argument('--plan-sha256',required=True);a=p.parse_args()
    try:
        raw=bounded(a.plan)
        if hashlib.sha256(raw).hexdigest()!=a.plan_sha256:raise ValueError('approved plan digest')
        r=review(json.loads(raw,object_pairs_hook=unique),json.loads(bounded(a.output),object_pairs_hook=unique))
    except (OSError,ValueError,TypeError,RecursionError):print(json.dumps({'status':'unavailable'}));return 2
    print(json.dumps(r,sort_keys=True));return int(not r['accepted'])
def cross_batch_on_basis(left,right,record_dim,dim,basis,*,missing):
    """Align explicit record labels and compute exact integer crosses in one batch."""
    import numpy as np
    import xarray as xr
    if type(record_dim) is not str or type(dim) is not str or record_dim==dim:
        raise ValueError('distinct record and component dimensions required')
    # The scalar contract is also the basis/zero-fill policy authority.
    if type(basis) is not list or len(basis)!=3 or any(type(v) is not str for v in basis):
        raise ValueError('three ordered labels required')
    validate({'basis':basis,'left':dict.fromkeys(basis,0),'right':dict.fromkeys(basis,0),'missing':missing})
    def inspect(v):
        if not isinstance(v,xr.DataArray) or len(v.dims)!=2 or set(v.dims)!={record_dim,dim} or v.dtype.kind not in ('i','u'):
            raise ValueError('two-dimensional integer record/component array required')
        if not 1<=v.sizes[record_dim]<=100000 or v.sizes[dim] not in (2,3):
            raise ValueError('bounded record/component extent')
        labels=[]
        for d in (record_dim,dim):
            if d not in v.coords or v.coords[d].dims!=(d,):raise ValueError('explicit labels required')
            names=v.coords[d].values.tolist()
            if any(type(n) is not str or not n or len(n)>128 for n in names) or len(set(names))!=len(names):
                raise ValueError('unique string labels required')
            labels.append(names)
        records,components=labels
        if not set(components)<=set(basis):raise ValueError('unknown component label')
        values=v.values
        if np.any(values>10**9) or (v.dtype.kind=='i' and np.any(values<-(10**9))):
            raise ValueError('integer value outside exact arithmetic scope')
        return records
    records=inspect(left);right_records=inspect(right)
    if set(records)!=set(right_records):raise ValueError('record rosters differ')
    a,b=(v.astype('int64').reindex({record_dim:records,dim:basis},fill_value=0).transpose(record_dim,dim) for v in (left,right))
    if a.coords[record_dim].values.tolist()!=records or b.coords[record_dim].values.tolist()!=records:
        raise ValueError('record alignment differs')
    av,bv=a.values,b.values
    oracle=np.stack((av[:,1]*bv[:,2]-av[:,2]*bv[:,1],
                     av[:,2]*bv[:,0]-av[:,0]*bv[:,2],
                     av[:,0]*bv[:,1]-av[:,1]*bv[:,0]),axis=1)
    result=xr.cross(a,b,dim=dim).transpose(record_dim,dim)
    if result.coords[record_dim].values.tolist()!=records or result.coords[dim].values.tolist()!=basis or not np.array_equal(result.values,oracle):
        raise ValueError('native result differs from independently computed cross roster')
    return result

if __name__=='__main__':raise SystemExit(main())
