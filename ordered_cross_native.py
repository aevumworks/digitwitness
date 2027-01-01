"""Actual labelled vector cross products with explicit source-order controls."""
import itertools,json
from ordered_cross_receipt import review,cross_on_basis

def run():
    import xarray as xr
    import pandas as pd
    import numpy as np
    rows=[]
    for order in itertools.permutations(('lon','lat','z')):
        basis=list(order)
        for side,removed in [('neither',None)]+[(side,c) for side in ('left','right') for c in basis]:
            a={'lon':1,'lat':2,'z':3};b={'lon':4,'lat':5,'z':6}
            if side=='left':a.pop(removed)
            if side=='right':b.pop(removed)
            plan={'basis':basis,'left':a,'right':b,'missing':'zero'}
            def data(v):
                labels=[c for c in basis if c in v]
                return xr.DataArray([v[c] for c in labels],dims='component',coords={'component':labels})
            left,right=data(a),data(b)
            actual=xr.cross(left,right,dim='component').sel(component=basis)
            direct=dict(zip(basis,[int(v) for v in actual.values.tolist()]))
            fixed=cross_on_basis(left,right,'component',basis,missing='zero');control=dict(zip(basis,[int(v) for v in fixed.values.tolist()]))
            receipt=review(plan,direct);corrected=review(plan,control)
            if not corrected['accepted']:raise ValueError('corrected basis mismatch')
            rows.append(dict(basis=basis,removed_from=side,removed=removed,observed=direct,receipt=receipt,corrected=corrected['accepted']))
    return dict(xarray=xr.__version__,pandas=pd.__version__,numpy=np.__version__,rows=rows)
if __name__=='__main__':print(json.dumps(run(),sort_keys=True,indent=2))
