"""Check odd-sized linear UTC median window results against a pinned roster."""
import argparse, hashlib, json
from pathlib import Path
from timetz_mad_receipt import utc_us
from wallclock_receipt import reject_pairs

METHODS = ("median", "continuous", "discrete")

def expected(plan):
    if type(plan) is not dict or set(plan) != {"labels","radius"}:
        raise ValueError("explicit roster and centered radius")
    labels, radius = plan["labels"], plan["radius"]
    if type(labels) is not list or not 1 <= len(labels) <= 100000 or type(radius) is not int or not 1 <= radius <= 100 or len(labels)<2*radius+1:
        raise ValueError("bounded roster and full odd windows")
    values = [utc_us(x) for x in labels]
    return {str(i):sorted(values[i-radius:i+radius+1])[radius]
            for i in range(radius,len(values)-radius)}

def review(plan, observed):
    want = expected(plan)
    if type(observed) is not dict:
        raise ValueError("explicit row result map")
    rows=[]
    for i, value in want.items():
        row=observed.get(i)
        if row is None:
            rows.append({"row":i,"expected_us":value,"matched":False,"reason":"missing"})
            continue
        if type(row) is not dict or set(row)!=set(METHODS):
            raise ValueError("three named median results required")
        got={}
        for m,v in row.items():
            # Normalized TIME outputs must be explicitly labeled Z by their producer.
            got[m]=utc_us(v)
        rows.append({"row":i,"expected_us":value,"observed_us":got,
                     "matched":all(v==value for v in got.values())})
    unexpected=sorted(set(observed)-want.keys())
    return {"matched":not unexpected and all(r["matched"] for r in rows),
            "rows":rows,"unexpected":unexpected}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("plan",type=Path);p.add_argument("results",type=Path)
    p.add_argument("--plan-sha256",required=True);a=p.parse_args()
    try:
        for path in (a.plan,a.results):
            if path.stat().st_size>16*1024*1024:raise ValueError("file size")
        raw=a.plan.read_bytes()
        if hashlib.sha256(raw).hexdigest()!=a.plan_sha256:raise ValueError("plan pin")
        result=review(json.loads(raw,object_pairs_hook=reject_pairs),
                      json.loads(a.results.read_bytes(),object_pairs_hook=reject_pairs))
    except (ValueError,TypeError,OSError,RecursionError,OverflowError):
        print('{"status":"unavailable"}');return 2
    print(json.dumps(result,sort_keys=True));return int(not result["matched"])

if __name__=="__main__":raise SystemExit(main())
