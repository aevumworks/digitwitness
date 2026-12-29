"""Actual native and explicit traces, each approved schedule in a fresh process."""
import hashlib
import itertools
import json
import os
from pathlib import Path
import subprocess
import sys
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from numpy_comparison_order_receipt import DTYPES,expected

def encode(x):return (json.dumps(x,sort_keys=True,separators=(",",":"))+"\n").encode()
def capture(op,dtype,order):
    flags=[True,False,True,False,True]
    values=[1,0,DTYPES[dtype][1],2,DTYPES[dtype][0]]
    schedule=(["binary","accumulate"] if order=="binary-first" else ["accumulate","binary"])*2
    plan=dict(schema="comparison-order-plan-v1",op=op,dtype=dtype,flags=flags,values=values,schedule=schedule)
    pin=hashlib.sha256(encode(plan)).hexdigest()
    fn=getattr(np,op);f=np.array(flags,dtype=bool);v=np.array(values,dtype=dtype)
    oracle=expected(op,dtype,flags,values)
    def trace(explicit):
        steps=[]
        for i,action in enumerate(schedule):
            try:
                if explicit:
                    a=fn(f.astype(dtype),v) if action=="binary" else fn.accumulate(v.astype(bool))
                else:
                    a=fn(f,v,dtype=bool) if action=="binary" else fn.accumulate(v,dtype=bool)
                row=dict(index=i,action=action,status="returned",dtype=str(a.dtype),values=a.tolist())
            except TypeError:row=dict(index=i,action=action,status="type_error",dtype=None,values=None)
            if explicit:assert row["status"]=="returned" and row["dtype"]=="bool" and row["values"]==oracle[action]
            steps.append(row)
        return dict(schema="comparison-order-trace-v1",plan_sha256=pin,steps=steps)
    return dict(plan=plan,native=trace(False),explicit=trace(True))

def main():
    if sys.argv[1:2]==["--worker"]:
        sys.stdout.buffer.write(encode(capture(*sys.argv[2:])))
        return
    out={}
    env=dict(os.environ,OPENBLAS_NUM_THREADS="1",OMP_NUM_THREADS="1",MKL_NUM_THREADS="1")
    for (op,dtype),order in itertools.product((("equal","int32"),("less","uint32"),("not_equal","int64")),("binary-first","accumulate-first")):
        r=subprocess.run([sys.executable,"-B",__file__,"--worker",op,dtype,order],capture_output=True,check=True,env=env,timeout=30)
        out[f"{op}-{dtype}-{order}"]=json.loads(r.stdout)
    sys.stdout.buffer.write(encode(out))
if __name__=="__main__":main()
