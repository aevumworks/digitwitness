"""Try the native Arrow identity captures without installing Arrow or NumPy."""
import copy
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
ROOT=Path(__file__).resolve().parent
PIN="2fc9fe6fc6fd963c60a387dfdf474fb5d43a87ba787a673f4d110d814c84ca61"
def encode(x):return (json.dumps(x,sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False)+"\n").encode()
def sha(raw):return hashlib.sha256(raw).hexdigest()
def run():
    raw=(ROOT/"examples"/"arrow-struct-captured.json").read_bytes()
    if sha(raw)!=PIN:raise ValueError("captured source digest mismatch")
    records=json.loads(raw);out={}
    with tempfile.TemporaryDirectory() as tmp:
        a=Path(tmp)/"plan.json";b=Path(tmp)/"candidate.json"
        def check(label,plan,candidate,rc,pin=None):
            approved=encode(plan);raw=candidate if isinstance(candidate,bytes) else encode(candidate)
            a.write_bytes(approved);b.write_bytes(raw)
            proc=subprocess.run([sys.executable,"-S","-B",str(ROOT/"arrow_struct_review.py"),str(a),str(b),
                                 "--require-plan-sha256",pin or sha(approved)],capture_output=True,text=True)
            if proc.returncode!=rc or a.read_bytes()!=approved or b.read_bytes()!=raw:
                raise RuntimeError((label,proc.returncode,proc.stdout,proc.stderr))
            out[label]=rc
        for label,entry in records.items():
            for kind in ("pylist","numpy","asarray","pandas","positional"):
                check(label+"/"+kind,entry["plan"],entry[kind],int(label in {"nul","int64"} and kind in {"numpy","asarray","pandas"}))
        row=records["ordinary"];plan=row["plan"];good=row["positional"]
        bad=copy.deepcopy(good);bad["rows"][0]["value"]["n"]=99
        check("wrong_value",plan,bad,1)
        bad=copy.deepcopy(good);bad["rows"][0]["value"]["n"]=1.0
        check("wrong_type",plan,bad,1)
        bad=copy.deepcopy(good);bad["rows"].reverse();check("reordered_rows",plan,bad,2)
        bad=copy.deepcopy(good);bad["rows"].pop();check("truncated",plan,bad,2)
        bad=copy.deepcopy(good);bad["plan_sha256"]="0"*64;check("stale",plan,bad,2)
        check("unapproved_plan",plan,good,2,pin="0"*64)
        check("duplicate_json",plan,b'{"schema":"x","schema":"y"}',2)
    return {"checks":len(out),"matches":sum(v==0 for v in out.values()),"mismatches":sum(v==1 for v in out.values()),
            "unavailable":sum(v==2 for v in out.values()),"cases":out}
if __name__=="__main__":print(json.dumps(run(),sort_keys=True,indent=2))
