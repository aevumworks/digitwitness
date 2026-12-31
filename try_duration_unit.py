"""No-install replay of pinned native duration JSON captures."""
import hashlib,json,subprocess,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parent
PINS={"2134":"01db34c8eef91d30003c339fcbd19283cc0d975fdd220f8b54e723e70d438ce9",
      "2144":"eb60699c105ed62a0a28b7cc8c7767136ef94dea12cce58dda3d3ce0dbc9b0da"}
CASES={u+"-"+k+"-"+r:(1 if u=="milliseconds" and k=="subclass" else 0)
       for u in ("seconds","milliseconds") for k in ("builtin","subclass") for r in ("adapter","model")}

def sha(raw):return hashlib.sha256(raw).hexdigest()
def enc(value):return json.dumps(value,sort_keys=True,separators=(",",":")).encode()

def run():
    reports=[]
    with tempfile.TemporaryDirectory(prefix="duration trial ") as td:
        a=Path(td)/"approved.json";b=Path(td)/"received.json"
        for version,pin in PINS.items():
            raw=(ROOT/("duration-unit-"+version+"-captured.json")).read_bytes()
            if sha(raw)!=pin:raise ValueError("capture pin mismatch")
            data=json.loads(raw)
            if [r["case"] for r in data["cases"]]!=list(CASES):raise ValueError("capture roster mismatch")
            work=[]
            for r in data["cases"]:
                code=CASES[r["case"]]
                work.append((r["case"],r["plan"],r["received_json"].encode(),code,[str(i) for i in range(1,12)] if code else [],False))
            good=data["cases"][4]
            values=json.loads(good["received_json"])["rows"]
            work.extend([
                ("missing",good["plan"],enc({"rows":values[:-1]}),1,[],False),
                ("reordered",good["plan"],enc({"rows":values[::-1]}),1,[],False),
                ("duplicate-row",good["plan"],enc({"rows":values+[values[0]]}),2,None,False),
                ("wrong-pin",good["plan"],good["received_json"].encode(),2,None,True)])
            for name,plan,received,code,different,badpin in work:
                approved=enc(plan);a.write_bytes(approved);b.write_bytes(received)
                r=subprocess.run([sys.executable,"-S","-B",str(ROOT/"duration_unit_receipt.py"),str(a),str(b),
                                  "--require-approved-sha256","0"*64 if badpin else sha(approved)],
                                 capture_output=True,timeout=15)
                if r.returncode!=code or a.read_bytes()!=approved or b.read_bytes()!=received:
                    raise ValueError("receipt verdict or input changed")
                result=json.loads(r.stdout)
                if code!=2 and result["different"]!=different:raise ValueError("wrong row discrepancy")
                reports.append({"pydantic":data["pydantic"],"case":name,"exit":code,"different":different})
    return {"versions":2,"native_serializations_this_run":0,"inputs_unchanged":True,"cases":reports}

if __name__=="__main__":print(json.dumps(run(),sort_keys=True,indent=2))
