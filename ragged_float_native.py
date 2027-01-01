import json
import polars as pl
from polars.testing import assert_series_equal, assert_frame_equal
from ragged_float_receipt import review


def study():
    rows=[]
    for base in (0.5,1.0,-2.5):
        for size in (1,2,4):
            for extra in (1,2):
                short=[base]*size;long=[base]*(size+extra)
                for a,b in (([short],[long]),([long],[short]),([short],[short]),([short],[long[:-1]+[base+1.0]]),([[7.0],short],[[7.0],long])):
                    expected=review(a,b)['ok']
                    x=pl.Series('x',a,dtype=pl.List(pl.Float64));y=pl.Series('x',b,dtype=pl.List(pl.Float64))
                    for kind,call in [('series',lambda:assert_series_equal(x,y,check_order=True,check_exact=True)),('frame',lambda:assert_frame_equal(x.to_frame(),y.to_frame(),check_row_order=True,check_exact=True))]:
                        try:call();native=True
                        except AssertionError:native=False
                        rows.append(dict(base=base,size=size,extra=extra,kind=kind,a=a,b=b,expected=expected,native=native))
    return dict(polars=pl.__version__,rows=rows,false_accepts=sum(r['native'] and not r['expected'] for r in rows),false_rejects=sum(not r['native'] and r['expected'] for r in rows))

if __name__=='__main__': print(json.dumps(study(),sort_keys=True,separators=(',',':')))
