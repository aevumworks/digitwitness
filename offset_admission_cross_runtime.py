"""Native Node Date projection and exact adapter compared against independent Python admission."""
from offset_admission_receipt import admit,verify_batch
from datetime import datetime,timezone
from itertools import product
from pathlib import Path
import subprocess,json,hashlib
from collections import Counter

ROOT=Path(__file__).resolve().parent
def encode(x):return (json.dumps(x,sort_keys=True,separators=(",",":"),ensure_ascii=True)+"\n").encode()
def native(rows):
    js=r'''import {admit} from './offset_admission_adapter.mjs';
let text="";for await(const part of process.stdin)text+=part;
let inputs=JSON.parse(text);
let actual=inputs.map(s=>{let ms=Date.parse(s),receipt=null;try{receipt=admit(s)}catch{}
return {date_us:Number.isNaN(ms)?null:String(BigInt(ms)*1000n),receipt}});
console.log(JSON.stringify(actual))
'''
    return json.loads(subprocess.run(["node","--input-type=module","-e",js],input=json.dumps(rows),text=True,capture_output=True,check=True,cwd=ROOT,timeout=30).stdout)
def expected(raw):
    try:return admit(raw)
    except (ValueError,OverflowError):return None
def micros(r):
    dt=datetime.fromisoformat(r["utc"]);delta=dt-datetime(1970,1,1,tzinfo=timezone.utc)
    return str((delta.days*86400+delta.seconds)*1000000+delta.microseconds)
def run():
    rows=[]
    for day,clock,frac,off in product(("0001-01-01","0099-12-31","0100-02-28","1900-02-29","2000-02-29","2024-02-29","2025-02-28","2025-02-29","2025-02-30","2025-04-31","9999-12-31"),
                                      ("00:00:00","23:59:59"),("",".001",".000001",".000999",".123456",".999999"),("Z","+05:30","-05:00","+05:75","-00:00","+2359","-2359")):
        rows.append(day+"T"+clock+frac+off)
    rows.extend(("2026-01-01T00:00:00Z\n","2026-01-01T00:00:00+٠٥:٣٠","2026-01-01T00:00:60Z","2026-01-01T00:00:00.1234567Z","0"))
    observed=native(rows)
    if len(observed)!=len(rows):raise ValueError("incomplete native receipt roster")
    counts=Counter();plan=[];captures=[]
    # Raw Date is measured separately; its permissive behavior and ms precision
    # are not claims of violating the ECMAScript specification.
    for i,(raw,o) in enumerate(zip(rows,observed)):
        r=expected(raw)
        if o["receipt"]!=r:raise ValueError("cross-runtime adapter difference")
        value=o["date_us"]
        counts["correct_reject" if value is None and r is None else "false_reject" if value is None else "normalized_out_of_profile" if r is None else "exact" if value==micros(r) else "precision_loss"]+=1
        if r is not None:
            id=f"event-{i:04d}";plan.append({"id":id,"literal":raw});captures.append({"id":id,**o["receipt"]})
    approved=encode({"events":plan});pin=hashlib.sha256(approved).hexdigest()
    capture=encode({"plan_sha256":pin,"events":captures})
    review=verify_batch(approved,capture,pin)
    if not review["matched"]:raise ValueError("independent verifier differs")
    return {"cases":len(rows),"valid":len(plan),"rejected":len(rows)-len(plan),"cross_runtime_differences":0,
            "native_date_counts":dict(counts),"receipt":review}
if __name__=="__main__":print(json.dumps(run(),sort_keys=True))
