"""Replay three real ONNX reference-operator observations without dependencies."""
import hashlib
import json
from pathlib import Path
from causal_prefix_receipt import review

PIN="2fca2356a453b7df6e8901ffaf19f897d0b0811e7daa6e13088acea2e5cc5c08"


def trial():
    raw=Path(__file__).with_name("causal-prefix-demo.json").read_bytes()
    if hashlib.sha256(raw).hexdigest()!=PIN:raise ValueError("capture digest differs")
    d=json.loads(raw)
    results={}
    for name,actual in d["observations"].items():
        result,code=review(d["plan"],actual)
        results[name]={"exit":code,"receipt":result}
    ok={k:v["exit"] for k,v in results.items()}=={"causal":0,"unrestricted":1,"constant":2}
    return {"demo_ok":ok,"capture_sha256":PIN,"results":results}


if __name__=="__main__":
    r=trial();print(json.dumps(r,sort_keys=True));raise SystemExit(int(not r["demo_ok"]))
