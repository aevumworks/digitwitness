"""Read-only HDF5 file adapter for the ordered selection receipt (trusted files)."""
import argparse,hashlib,io,json,os,stat
from pathlib import Path
from scalar_table_search import read
from hdf5_index_receipt import expected,review,MAX_ROWS

MAX_BYTES=32*1024*1024

def snapshot(path):
    path=Path(path);before=path.lstat()
    if not stat.S_ISREG(before.st_mode) or before.st_size>MAX_BYTES:
        raise ValueError("bounded regular file required")
    with path.open("rb") as f:
        opened=os.fstat(f.fileno())
        if not os.path.samestat(before,opened):raise ValueError("file identity changed")
        raw=f.read(MAX_BYTES+1)
    if len(raw)>MAX_BYTES:raise ValueError("file byte budget")
    return raw

def vector(f,name):
    import h5py
    if not isinstance(f.get(name,getlink=True),h5py.HardLink):
        raise ValueError("direct root dataset required")
    d=f[name]
    if (not isinstance(d,h5py.Dataset) or d.ndim!=1 or d.shape[0]>MAX_ROWS
            or d.dtype.kind!="i" or d.dtype.itemsize!=8
            or d.is_virtual or d.external or d.id.get_create_plist().get_nfilters()):
        raise ValueError("bounded ordinary unfiltered signed int64 vector")
    return d[:].tolist()

def review_files(plan,approved_raw,observed_raw,approved_pin):
    import h5py
    if len(approved_raw)>MAX_BYTES or len(observed_raw)>MAX_BYTES or hashlib.sha256(approved_raw).hexdigest()!=approved_pin:
        raise ValueError("approved HDF5 pin or byte budget")
    expected(plan)
    with h5py.File(io.BytesIO(approved_raw),"r") as f:
        source=vector(f,"source")
    if source!=plan["source"]:raise ValueError("pinned source disagrees with plan")
    with h5py.File(io.BytesIO(observed_raw),"r") as f:
        observed=dict(read=vector(f,"read"),after=vector(f,"after"))
    r=review(plan,observed)
    r.update(approved_sha256=approved_pin,observed_sha256=hashlib.sha256(observed_raw).hexdigest())
    return r

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("plan",type=Path);p.add_argument("approved",type=Path);p.add_argument("observed",type=Path)
    p.add_argument("--plan-sha256",required=True);p.add_argument("--approved-sha256",required=True);a=p.parse_args()
    try:
        raw,plan=read(a.plan)
        if hashlib.sha256(raw).hexdigest()!=a.plan_sha256:raise ValueError("approved plan pin")
        r=review_files(plan,snapshot(a.approved),snapshot(a.observed),a.approved_sha256)
    except (ValueError,TypeError,OSError,KeyError,RuntimeError,ImportError,RecursionError,OverflowError):
        p.exit(2,"HDF5 file evidence unavailable\n")
    print(json.dumps(r,sort_keys=True));return int(not r["matched"])
if __name__=="__main__":raise SystemExit(main())
