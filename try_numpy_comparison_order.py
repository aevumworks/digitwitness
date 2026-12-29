"""No-install exercise of the comparison trace reviewer using native captures."""
import copy
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
ROOT=Path(__file__).resolve().parent
PIN="b34fec9259e9b2f230cf863d4662ac616409b392e05bb9a80ed08b6ae2c73e2d"
def encode(x):return (json.dumps(x,sort_keys=True,separators=(",",":"))+"\n").encode()
def sha(raw):return hashlib.sha256(raw).hexdigest()
def run():
    data=(ROOT/"examples"/"numpy-comparison-traces.json").read_bytes()
    if sha(data)!=PIN:raise ValueError("captured trace bytes differ")
    fixture=json.loads(data);out={}
    with tempfile.TemporaryDirectory() as tmp:
        a=Path(tmp)/"plan.json";b=Path(tmp)/"trace.json"
        def check(label,plan,trace,rc,pin=None):
            approved=encode(plan);raw=trace if isinstance(trace,bytes) else encode(trace)
            a.write_bytes(approved);b.write_bytes(raw)
            proc=subprocess.run([sys.executable,"-S","-B",str(ROOT/"numpy_comparison_order_review.py"),str(a),str(b),
                "--require-plan-sha256",pin or sha(approved)],capture_output=True,text=True)
            if proc.returncode!=rc or a.read_bytes()!=approved or b.read_bytes()!=raw:
                raise RuntimeError((label,proc.returncode,proc.stdout,proc.stderr))
            out[label]=rc
        for label,row in fixture.items():
            check(label+"/native",row["plan"],row["native"],1)
            check(label+"/explicit",row["plan"],row["explicit"],0)
        row=fixture["equal-int32-binary-first"];plan=row["plan"];good=row["explicit"]
        bad=copy.deepcopy(good);bad["steps"][0]["values"][0]=not bad["steps"][0]["values"][0]
        check("wrong_value",plan,bad,1)
        bad=copy.deepcopy(good);bad["steps"].reverse();check("reordered_steps",plan,bad,2)
        bad=copy.deepcopy(good);bad["steps"].pop();check("truncated",plan,bad,2)
        bad=copy.deepcopy(good);bad["steps"][0]["values"][0]=1;check("integer_not_boolean",plan,bad,2)
        bad=copy.deepcopy(good);bad["plan_sha256"]="0"*64;check("stale_trace",plan,bad,2)
        check("unapproved_plan",plan,good,2,pin="0"*64)
        check("duplicate_json",plan,b'{"schema":"a","schema":"b"}',2)
    return {"checks":len(out),"matches":sum(v==0 for v in out.values()),
            "mismatches":sum(v==1 for v in out.values()),"unavailable":sum(v==2 for v in out.values()),"cases":out}
if __name__=="__main__":print(json.dumps(run(),sort_keys=True,indent=2))
