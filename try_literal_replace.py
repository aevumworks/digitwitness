"""Replay two pinned native dataframe captures without importing pandas."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT=Path(__file__).resolve().parent
PINS={"223":"5a5f6b02309dda51113e28234a131cda4eefbd0268d83c38b8830da9e19e3ff4",
      "312":"c62ac29a778c8330c1615298083d7b10765b47c3d0658c5fa4afae342a4eb952"}
CHANGED=["0","1","11","2","3","4","5","8","9"]
NATIVE={"zero_sensitive":(0,[]),"zero_insensitive":(1,CHANGED),
        "escaped_newline":(1,CHANGED),"literal_backref":(0,[]),
        "backref_error":(2,None),"ordinary_insensitive":(0,[])}

def sha(raw):return hashlib.sha256(raw).hexdigest()
def enc(v):return json.dumps(v,sort_keys=True,separators=(",",":")).encode()

def run():
    results=[]
    with tempfile.TemporaryDirectory(prefix="字面替换 trial ") as td:
        root=Path(td);a,b=root/"approved.json",root/"observed.json"
        for tag,pin in PINS.items():
            raw=(ROOT/f"literal-replace-{tag}-captured.json").read_bytes()
            if sha(raw)!=pin:raise ValueError("native capture digest mismatch")
            d=json.loads(raw)
            if [r["case"] for r in d["cases"]]!=list(NATIVE):raise ValueError("capture roster mismatch")
            cases=[]
            for r in d["cases"]:
                code,changed=NATIVE[r["case"]]
                cases.append((r["case"],r["plan"],r["observed"],code,changed,[],False))
                if bool(r["error"])!=(code==2):raise ValueError("producer error classification")
            good=d["cases"][-1];rows=good["observed"]
            cases.extend((("reordered",good["plan"],list(reversed(rows)),0,[],[],False),
                          ("missing",good["plan"],rows[:-1],1,[],["11"],False),
                          ("wrong_pin",good["plan"],rows,2,None,[],True)))
            for label,plan,observed,code,changed,missing,wrong in cases:
                approved,received=enc(plan),enc(observed);a.write_bytes(approved);b.write_bytes(received)
                q=subprocess.run([sys.executable,"-S","-B",str(ROOT/"literal_replace_receipt.py"),str(a),str(b),
                                  "--plan-sha256","0"*64 if wrong else sha(approved)],capture_output=True,timeout=15)
                if q.returncode!=code or a.read_bytes()!=approved or b.read_bytes()!=received:
                    raise ValueError("verdict or source changed")
                if code!=2:
                    result=json.loads(q.stdout)
                    if result["changed_ids"]!=changed or result["missing_ids"]!=missing:
                        raise ValueError("wrong row findings")
                results.append({"pandas":d["pandas"],"case":label,"exit":code,"changed_ids":changed})
    return {"versions":2,"native_dataframes_this_run":0,"files_unchanged":True,"cases":results}

if __name__=="__main__":print(json.dumps(run(),sort_keys=True,indent=2))
