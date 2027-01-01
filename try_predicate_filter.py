"""Read actual small DuckDB result captures and reject a constructed equal-count swap."""
import hashlib
import json
from pathlib import Path
from predicate_filter_receipt import review
PIN="7c4844f2c436b8d02ab864cd9c80246aef30e0f0426a646326457d573629acfb"


def trial():
    raw=Path(__file__).with_name("predicate-filter-demo.json").read_bytes()
    if hashlib.sha256(raw).hexdigest()!=PIN:raise ValueError("capture pin")
    d=json.loads(raw);results=[]
    for case in d["cases"]:
        plan=case["plan"]
        for key,actual in case["observations"].items():
            results.append({"kind":plan["kind"],"control":key,**review(plan,actual)})
        # Deliberate receiver-side identity swap, not an actual SQL error.
        wrong={"ids":[0,3]}
        results.append({"kind":plan["kind"],"control":"constructed_swap",**review(plan,wrong)})
    ok=all(r["matched"]==(r["control"]!="constructed_swap") for r in results)
    return {"demo_ok":ok,"capture_sha256":PIN,"results":results}

if __name__=="__main__":
    r=trial();print(json.dumps(r,sort_keys=True));raise SystemExit(int(not r["demo_ok"]))
