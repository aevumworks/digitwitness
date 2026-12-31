"""Actual h5py writes on tiny invented files; all observations after reopen."""
from pathlib import Path
from tempfile import TemporaryDirectory
import hashlib,json
import h5py
import numpy as np
from compound_field_receipt import review


def convert(records,names):
    return [{"id":int(r["id"]),"pos":{k:int(r["pos"][k]) for k in names},"tag":int(r["tag"])} for r in records]


def run():
    results=[]
    with TemporaryDirectory() as folder:
        path=Path(folder)/"points.h5"
        for names in (("x","y"),("x","y","z")):
            dtype=np.dtype([("id","i8"),("pos",[(k,"i8") for k in names]),("tag","i8")])
            original=np.zeros(4,dtype=dtype)
            original["id"]=range(1,5);original["tag"]=range(100,104)
            for j,k in enumerate(names):original["pos"][k]=np.arange(4)+j*20
            before=convert(original,names)
            for start,count in ((0,4),(1,2),(3,1)):
                for edit in (False,True):
                    replacement=original["pos"][start:start+count].copy()
                    if edit:
                        for k in names:replacement[k]+=700
                    plan={"before":before,"field":"pos","start":start,"replacement":[{k:int(r[k]) for k in names} for r in replacement]}
                    for mode in ("structured","tuples","whole-record-control"):
                        with h5py.File(path,"w") as f:
                            ds=f.create_dataset("points",data=original);error=None
                            try:
                                if mode=="structured":ds["pos",slice(start,start+count)]=replacement
                                elif mode=="tuples":ds["pos",slice(start,start+count)]=[tuple(int(r[k]) for k in names) for r in replacement]
                                else:
                                    records=ds[start:start+count];records["pos"]=replacement;ds[start:start+count]=records
                            except (ValueError,TypeError) as exc:error=type(exc).__name__
                        with h5py.File(path,"r") as f:after=convert(f["points"][:],names)
                        report=review(plan,{"producer_completed":error is None,"after":after})
                        if mode=="whole-record-control":assert report["matched"],report
                        results.append(dict(fields=len(names),start=start,count=count,edit=edit,mode=mode,error=error,report=report))
    return {"h5py":h5py.__version__,"numpy":np.__version__,"cases":len(results),
            "by_mode":{m:{"errors":sum(r["error"] is not None for r in results if r["mode"]==m),"exact_after":sum(r["report"]["after_matches"] for r in results if r["mode"]==m),"pass":sum(r["report"]["matched"] for r in results if r["mode"]==m)} for m in ("structured","tuples","whole-record-control")},
            "rows_sha256":hashlib.sha256(json.dumps(results,sort_keys=True,separators=(",",":")).encode()).hexdigest()}
if __name__=="__main__":print(json.dumps(run(),indent=2,sort_keys=True))
