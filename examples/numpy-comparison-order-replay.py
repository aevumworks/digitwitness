"""Fresh process per ufunc/dtype/order: native vs explicit comparison contracts."""
import concurrent.futures
import itertools
import json
import os
from pathlib import Path
import subprocess
import sys
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from numpy_comparison_order_receipt import expected,explicit_numpy,DTYPES,OPS

def worker(op,dtype,order):
    f=[True,False,True,False,True]
    v=[1,0,DTYPES[dtype][1],2,DTYPES[dtype][0]]
    fn=getattr(np,op);flags=np.array(f,dtype=bool);nums=np.array(v,dtype=dtype)
    oracle=expected(op,dtype,f,v)
    native=[]
    schedule=["binary","accumulate"] if order=="binary-first" else ["accumulate","binary"]
    # Repeat the same operations in the same process after warming.
    for action in schedule*2:
        try:
            a=fn(flags,nums,dtype=bool) if action=="binary" else fn.accumulate(nums,dtype=bool)
            values=a.tolist()
            native.append({"action":action,"state":"match" if a.dtype==np.dtype(bool) and values==oracle[action] else "different","values":values})
        except TypeError:
            native.append({"action":action,"state":"type_error"})
    explicit=[]
    for _ in range(2):
        explicit.append(explicit_numpy(op,dtype,f,v))
    assert all(x==oracle for x in explicit),(op,dtype,order,explicit,oracle)
    return {"op":op,"dtype":dtype,"order":order,"native":native,"explicit_matches":4,"oracle":oracle}

def run():
    args=list(itertools.product(OPS,DTYPES,("binary-first","accumulate-first")))
    env=dict(os.environ,OPENBLAS_NUM_THREADS="1",OMP_NUM_THREADS="1",MKL_NUM_THREADS="1")
    def process(case):
        p=subprocess.run([sys.executable,"-B",__file__,"--worker",*case],check=True,capture_output=True,text=True,env=env,timeout=30)
        return json.loads(p.stdout)
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
        rows=list(pool.map(process,args))
    counts={"processes":len(rows),"native_calls":sum(len(x["native"]) for x in rows),"explicit_calls":sum(x["explicit_matches"] for x in rows)}
    for state in ("match","different","type_error"):
        counts[state]=sum(r["state"]==state for x in rows for r in x["native"])
    groups={}
    for row in rows:
        key=row["op"]+"/"+row["dtype"]
        groups.setdefault(key,[]).append(row)
    changed=0
    for rows2 in groups.values():
        a,b=rows2
        for action in ("binary","accumulate"):
            x=[r["state"] for r in a["native"] if r["action"]==action]
            y=[r["state"] for r in b["native"] if r["action"]==action]
            changed+=x!=y
    counts["order_sensitive_operation_pairs"]=changed
    return {"numpy":np.__version__,"counts":counts,"cases":rows}

if __name__=="__main__":
    print(json.dumps(worker(*sys.argv[2:]) if sys.argv[1:2]==["--worker"] else run(),sort_keys=True,separators=(",",":")))
