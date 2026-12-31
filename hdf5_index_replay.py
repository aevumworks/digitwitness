"""Local HDF5 read/write identity on tiny synthetic one-dimensional datasets."""
import itertools,json,tempfile
from pathlib import Path
import h5py
import numpy as np
from hdf5_index_receipt import schedule,expected,review

def run():
    counts={}
    examples=[]
    source=[10*i for i in range(9)]
    with tempfile.TemporaryDirectory() as tmp:
        with h5py.File(Path(tmp)/"选择 试验.h5","w") as f:
            d=f.create_dataset("x",data=np.array(source,dtype="i8"))
            for k in (2,3,4):
                for idx in itertools.permutations((0,1,3,5,8),k):
                    # Distinct values make a reordered write observable.
                    plan=dict(source=source,indices=list(idx),replacement=[-10-j for j in range(k)])
                    want=expected(plan);s=schedule(plan)
                    for dtype in ("u1","u2","u4","u8","i8"):
                        r=counts.setdefault(dtype,dict(cases=0,native_read_rejected=0,native_write_rejected=0,
                            wrong_reads=0,wrong_writes=0,rejected_write_changed=0,adapter_wrong=0,guard_wrong=0))
                        r["cases"]+=1
                        d[:]=source;arr=np.array(idx,dtype=dtype)
                        try:
                            got=d[arr].tolist();r["wrong_reads"]+=got!=want["read"]
                        except (TypeError,ValueError):r["native_read_rejected"]+=1;got=None
                        try:
                            d[arr]=plan["replacement"]
                            after=d[:].tolist();r["wrong_writes"]+=after!=want["after"]
                        except (TypeError,ValueError):
                            r["native_write_rejected"]+=1;after=d[:].tolist()
                            r["rejected_write_changed"]+=after!=source
                        if dtype=="u8" and got is not None and got!=want["read"] and len(examples)<4:
                            examples.append(dict(plan=plan,read=got,after=after,expected=want))
                        d[:]=source
                        ordered=d[s["sorted_indices"]].tolist()
                        restored=[ordered[i] for i in s["restore_order"]]
                        d[s["sorted_indices"]]=s["sorted_replacement"]
                        obs=dict(read=restored,after=d[:].tolist())
                        rr=review(plan,obs)
                        r["adapter_wrong"]+=not rr["matched"]
                        r["guard_wrong"]+=bool(rr["unselected_difference_positions"])
    return dict(h5py=h5py.__version__,numpy=np.__version__,counts=counts,examples=examples)
if __name__=="__main__":print(json.dumps(run(),sort_keys=True,indent=2))
