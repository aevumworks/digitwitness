"""Native no-service Parquet conversion and direct delivery receipt controls."""
import subprocess,sys,json,tempfile
from pathlib import Path
from arrow_snapshot_review import sha

def replay():
    import pyarrow as pa
    import pyarrow.parquet as pq
    root=Path(__file__).resolve().parent
    with tempfile.TemporaryDirectory(prefix="时间 戳 ") as t:
        d=Path(t);a=d/"approved.parquet";b=d/"received.parquet";p=d/"plan.json"
        values=[-1001,-1000,-999,-1,0,1,999,1000,1001,None]
        ids=["r"+str(i) for i in range(len(values))]
        def table(keys,v,unit,zone="UTC"):
            return pa.table(dict(key=pa.array(keys,type=pa.string()),time=pa.array(v,type=pa.timestamp(unit,zone))))
        pq.write_table(table(ids,values,"ns"),a)
        approved=sha(a.read_bytes())
        trunc=[None if v is None else (-1 if v<0 else 1)*(abs(v)//1000) for v in values]
        floor=[None if v is None else v//1000 for v in values]
        cases=[]
        for name,keys,v,zone,policy,code in [
            ("native_truncate",ids,trunc,"UTC","truncate",0),
            ("reordered",ids[::-1],trunc[::-1],"UTC","truncate",0),
            ("floor_not_truncate",ids,floor,"UTC","truncate",1),
            ("exact_unrepresentable",ids,trunc,"UTC","exact",1),
            ("missing",ids[:-1],trunc[:-1],"UTC","truncate",1),
            ("null_changed",ids,trunc[:-1]+[0],"UTC","truncate",1),
            ("zone_changed",ids,trunc,None,"truncate",1),
        ]:
            if name=="native_truncate":
                pq.write_table(table(ids,values,"ns"),b,coerce_timestamps="us",allow_truncated_timestamps=True)
            else:pq.write_table(table(keys,v,"us",zone),b)
            plan=dict(source_sha256=approved,id_column="key",timestamp_column="time",
                      source_unit="ns",target_unit="us",zone="UTC",policy=policy)
            raw=json.dumps(plan).encode();p.write_bytes(raw);pin=sha(raw);before=sha(b.read_bytes())
            proc=subprocess.run([sys.executable,"-B",str(root/"parquet_timestamp_unit_review.py"),
                                 str(a),str(b),str(p),"--require-contract-sha256",pin],
                                capture_output=True,timeout=20)
            if proc.returncode!=code:raise RuntimeError(name+":"+str(proc.stderr))
            r=json.loads(proc.stdout)
            if sha(a.read_bytes())!=approved or sha(b.read_bytes())!=before:raise RuntimeError("input changed")
            cases.append(dict(case=name,exit=code,changed=r["changed_ids"],missing=r["missing_ids"],
                              null_changed=r["null_changed_ids"],unrepresentable=r["unrepresentable_ids"],
                              declaration_matches=r["declaration_matches"]))
        p.write_bytes(raw)
        proc=subprocess.run([sys.executable,"-B",str(root/"parquet_timestamp_unit_review.py"),
                             str(a),str(b),str(p),"--require-contract-sha256","0"*64],capture_output=True,timeout=20)
        if proc.returncode!=2:raise RuntimeError("pin refusal")
        cases.append(dict(case="wrong_pin",exit=2))
        plan["source_sha256"]="0"*64
        bad=json.dumps(plan).encode()
        p.write_bytes(bad)
        proc=subprocess.run([sys.executable,"-B",str(root/"parquet_timestamp_unit_review.py"),
                             str(a),str(b),str(p),"--require-contract-sha256",sha(bad)],capture_output=True,timeout=20)
        if proc.returncode!=2:raise RuntimeError("source pin refusal")
        cases.append(dict(case="wrong_source_pin",exit=2))
        p.write_bytes(raw)
        pq.write_table(table(ids[:-1]+[ids[0]],trunc,"us"),b)
        proc=subprocess.run([sys.executable,"-B",str(root/"parquet_timestamp_unit_review.py"),
                             str(a),str(b),str(p),"--require-contract-sha256",pin],capture_output=True,timeout=20)
        if proc.returncode!=2:raise RuntimeError("duplicate ID refusal")
        cases.append(dict(case="duplicate_received_id",exit=2))
    return dict(arrow=pa.__version__,cases=cases)

if __name__=="__main__":print(json.dumps(replay(),sort_keys=True,indent=2))
