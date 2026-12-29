"""No-install verification of the captured controlled ownership experiments."""
import copy
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
ROOT=Path(__file__).resolve().parent
PIN="b60312880784bfb3971f1722eb38c194738425beef50c3558eda1cc21ba06f6e"
def encode(x):return (json.dumps(x,sort_keys=True,separators=(",",":"))+"\n").encode()
def sha(raw):return hashlib.sha256(raw).hexdigest()

def run():
    raw=(ROOT/"examples"/"arrow-snapshot-captured.json").read_bytes()
    if sha(raw)!=PIN:raise ValueError("capture digest mismatch")
    fixture=json.loads(raw);out={}
    with tempfile.TemporaryDirectory() as tmp:
        a=Path(tmp)/"plan.json";b=Path(tmp)/"trace.json"
        def check(label,plan,trace,rc,pin=None):
            approved=encode(plan);raw=trace if isinstance(trace,bytes) else encode(trace)
            a.write_bytes(approved);b.write_bytes(raw)
            p=subprocess.run([sys.executable,"-S","-B",str(ROOT/"arrow_snapshot_review.py"),str(a),str(b),
                              "--require-plan-sha256",pin or sha(approved)],capture_output=True,text=True)
            if p.returncode!=rc or a.read_bytes()!=approved or b.read_bytes()!=raw:
                raise RuntimeError((label,p.returncode,p.stdout,p.stderr))
            out[label]=rc
        failures={"datetime64[ns]/full","timedelta64[ms]/slice","int64/chunked-one"}
        for label,row in fixture.items():
            check(label+"/native",row["plan"],row["native"],int(label in failures))
            check(label+"/owned",row["plan"],row["owned"],0)
        row=fixture["datetime64[ns]/full"];p=row["plan"];good=row["owned"]
        wrong=copy.deepcopy(good);wrong["source_after_change"]=wrong["source_before"]
        check("mutation_not_performed",p,wrong,1)
        wrong=copy.deepcopy(good);wrong["snapshot_after_change"][0]=99
        check("snapshot_changes_despite_flag",p,wrong,1)
        wrong=copy.deepcopy(good);wrong["source_after_write"][0]=77
        check("writeback_leaks",p,wrong,1)
        wrong=copy.deepcopy(good);wrong["snapshot_after_write"]=wrong["snapshot_before"]
        check("write_not_performed",p,wrong,1)
        wrong=copy.deepcopy(good);wrong["source_before"].pop()
        check("truncated",p,wrong,2)
        wrong=copy.deepcopy(good);wrong["plan_sha256"]="0"*64
        check("stale",p,wrong,2)
        check("unapproved_plan",p,good,2,pin="0"*64)
        check("duplicate_json",p,b'{"schema":"a","schema":"b"}',2)
    return {"checks":len(out),"matches":sum(x==0 for x in out.values()),"mismatches":sum(x==1 for x in out.values()),
            "unavailable":sum(x==2 for x in out.values()),"cases":out}
if __name__=="__main__":print(json.dumps(run(),sort_keys=True,indent=2))
