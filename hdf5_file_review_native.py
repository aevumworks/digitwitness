"""Produce bounded synthetic HDF5 artifacts and verify them through the CLI."""
import hashlib,json,os,subprocess,sys,tempfile
from pathlib import Path
import h5py
import numpy as np
from hdf5_index_receipt import schedule

ROOT=Path(__file__).resolve().parent
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()

def run():
    outcomes={}
    with tempfile.TemporaryDirectory() as tmp:
        root=Path(tmp)
        plan=dict(source=[10*i for i in range(9)],indices=[8,1,5],replacement=[-8,-1,-5])
        pp=root/"批准 计划.json";pp.write_text(json.dumps(plan),encoding="utf8")
        bp=root/"批准 原文件.h5";op=root/"实际 文件.h5"
        with h5py.File(bp,"w") as f:f.create_dataset("source",data=np.array(plan["source"],dtype="i8"))
        s=schedule(plan)
        def produce(mode):
            with h5py.File(op,"w") as f:
                d=f.create_dataset("after",data=np.array(plan["source"],dtype="i8"))
                if mode=="native_unsigned":
                    idx=np.array(plan["indices"],dtype="u8");got=d[idx].tolist();d[idx]=plan["replacement"]
                else:
                    sorted_read=d[s["sorted_indices"]].tolist();got=[sorted_read[i] for i in s["restore_order"]]
                    d[s["sorted_indices"]]=s["sorted_replacement"]
                if mode=="guard_wrong":d[0]=99
                if mode=="read_wrong":got=got[::-1]
                if mode!="missing_read":f.create_dataset("read",data=np.array(got,dtype="i8"))
        for mode in ("mapped","native_unsigned","guard_wrong","read_wrong","missing_read"):
            produce(mode);pins=[sha(p) for p in (pp,bp,op)]
            cmd=[sys.executable,"-B",str(ROOT/"hdf5_file_review.py"),str(pp),str(bp),str(op),"--plan-sha256",pins[0],"--approved-sha256",pins[1]]
            p=subprocess.run(cmd,capture_output=True,text=True,cwd=root)
            if p.stdout:
                r=json.loads(p.stdout)
                outcomes[mode]={k:r[k] for k in ("matched","read_matches","after_matches","wrong_write_positions","unselected_difference_positions")}
            else:outcomes[mode]={"exit":p.returncode}
            assert pins==[sha(q) for q in (pp,bp,op)]
            assert p.returncode==({"mapped":0,"missing_read":2}.get(mode,1))
        produce("mapped");pins=[sha(p) for p in (pp,bp,op)]
        cmd=[sys.executable,"-B",str(ROOT/"hdf5_file_review.py"),str(pp),str(bp),str(op),"--plan-sha256",pins[0],"--approved-sha256","0"*64]
        p=subprocess.run(cmd,capture_output=True,cwd=root);outcomes["stale_approved_pin"]={"exit":p.returncode}
        assert p.returncode==2 and not p.stdout and pins==[sha(p) for p in (pp,bp,op)]
    return dict(h5py=h5py.__version__,numpy=np.__version__,outcomes=outcomes)
if __name__=="__main__":print(json.dumps(run(),sort_keys=True,indent=2))
