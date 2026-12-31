"""Offline actual captured two-version join evidence; no installed pandas."""
import hashlib,json,subprocess,sys,tempfile
from pathlib import Path

ROOT=Path(__file__).resolve().parent
PINS={"223":"401280d6bfb374c03d5f4e114e72cba1dc5ebf623a86e419ee0a345d912b107c",
      "312":"1366b8eab6aff40a09cf5c843b6fe4e67d10b65efcd51b0c5a25ccc6f4e34e7f"}
def sha(raw):return hashlib.sha256(raw).hexdigest()
def enc(v):return json.dumps(v,sort_keys=True,separators=(",",":")).encode()

def run():
    cases=[]
    with tempfile.TemporaryDirectory(prefix="分组 join trial ") as td:
        root=Path(td);a,b=root/"approved.json",root/"observed.json"
        for tag,pin in PINS.items():
            raw=(ROOT/f"grouped-join-{tag}-captured.json").read_bytes()
            if sha(raw)!=pin:raise ValueError("captured fixture digest mismatch")
            d=json.loads(raw);approved=enc(d["plan"]);a.write_bytes(approved)
            m=d["observations"]["merge"]
            for case,rows,code,changed in (
              ("join",d["observations"]["join"],1,["row1","row2"]),
              ("merge",m,0,[]),("reordered",list(reversed(m)),0,[]),
              ("missing",m[:-1],1,[]),("wrong_pin",m,2,None)):
                received=enc(rows);b.write_bytes(received)
                q=subprocess.run([sys.executable,"-S","-B",str(ROOT/"group_join_receipt.py"),str(a),str(b),
                                  "--plan-sha256","0"*64 if case=="wrong_pin" else sha(approved)],capture_output=True,timeout=30)
                if q.returncode!=code or a.read_bytes()!=approved or b.read_bytes()!=received:raise ValueError("verdict or readonly discrepancy")
                observed=json.loads(q.stdout) if code!=2 else None
                if observed is not None and (observed["changed_ids"]!=changed or observed["missing_ids"]!=(["row2"] if case=="missing" else [])):
                    raise ValueError("identity roster discrepancy")
                cases.append({"pandas":d["pandas"],"case":case,"exit":code,"changed_ids":changed})
    return {"cases":cases,"native_dataframes_this_run":0,"files_unchanged":True,"versions":2}
if __name__=="__main__":print(json.dumps(run(),sort_keys=True,indent=2))
