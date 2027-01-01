"""Compare 50,000 actual CSV deliveries to labelled native batch arithmetic."""
import argparse,csv,hashlib,io,json,tempfile,time
from pathlib import Path
from ordered_cross_receipt import cross_batch_on_basis
from ordered_cross_csv import approved,table,export,compare,publish

def run(timings=False):
    import numpy as np
    import xarray as xr
    n=50000;ids=[f'{i:06}' for i in range(n)];basis=['lon','lat','z'];rng=np.random.default_rng(301)
    a=rng.integers(-100000,100001,(n,2),dtype=np.int64);b=rng.integers(-100000,100001,(n,3),dtype=np.int64)
    left=xr.DataArray(a,dims=('record','component'),coords={'record':ids,'component':['lon','lat']})
    right=xr.DataArray(b[::-1],dims=('record','component'),coords={'record':ids[::-1],'component':basis})
    def encode(vals,records,cols):
        buf=io.StringIO(newline='');w=csv.writer(buf,lineterminator='\r\n');w.writerow(['record',*cols])
        for name,row in zip(records,vals):w.writerow([name,*map(int,row)])
        return buf.getvalue().encode()
    x=encode(a,ids,['lon','lat']);y=encode(b[::-1],ids[::-1],basis)
    p={'basis':basis,'missing':'zero','left_sha256':hashlib.sha256(x).hexdigest(),'right_sha256':hashlib.sha256(y).hexdigest()}
    start=time.perf_counter();native=cross_batch_on_basis(left,right,'record','component',basis,missing='zero');native_time=time.perf_counter()-start
    start=time.perf_counter();wanted=approved(p,x,y);raw=export(wanted,basis)
    with tempfile.TemporaryDirectory(prefix='cross-pressure-') as d:
        out=Path(d)/'delivered.csv';publish(out,raw);decoded=table(out.read_bytes(),basis,True)
        if not compare(wanted,decoded)['accepted']:raise ValueError('file readback differs')
        csv_time=time.perf_counter()-start
    actual={k:dict(zip(basis,row)) for k,row in zip(ids,native.values.tolist())}
    if not compare(wanted,actual)['accepted']:raise ValueError('native components differ')
    result=dict(records=n,components=3*n,csv_bytes=len(raw),output_sha256=hashlib.sha256(raw).hexdigest(),match=True)
    if timings:result.update(native_s=round(native_time,3),csv_export_and_readback_s=round(csv_time,3))
    return result
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--timings',action='store_true');a=p.parse_args()
    print(json.dumps(run(a.timings),sort_keys=True))
