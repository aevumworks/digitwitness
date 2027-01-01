"""Replay four actual ONNX masked attention captures without dependencies."""
import hashlib
import json
from pathlib import Path
from padding_output_receipt import review
PIN="e9da897af15e49c438471daf3f794e33387bf51f3b430d9194ce0cd223e11d79"

def trial():
    raw=Path(__file__).with_name("padding-output-demo.json").read_bytes()
    if hashlib.sha256(raw).hexdigest()!=PIN:raise ValueError("capture digest differs")
    d=json.loads(raw)
    reports={name:review(d["plan"],obs) for name,obs in d["observations"].items()}
    ok={name:r["matched"] for name,r in reports.items()}=={"correct":True,"ignored":False,"id-derived":False,"swapped":False}
    return {"demo_ok":ok,"capture_sha256":PIN,"reports":reports}
if __name__=="__main__":
    r=trial();print(json.dumps(r,sort_keys=True));raise SystemExit(int(not r["demo_ok"]))
