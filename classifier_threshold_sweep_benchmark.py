"""Small reproducible comparison of cumulative counts vs repeated exact scans."""
from classifier_threshold_sweep import sweep
from classifier_threshold_receipt import expected_counts
from time import perf_counter
from hashlib import sha256
import json


def benchmark():
    n=2000
    plan={"scores":[2**60+i for i in range(n)],"labels":[i%2 for i in range(n)]}
    t=perf_counter();actual=sweep(plan)["rows"];fast=perf_counter()-t
    t=perf_counter()
    expected=[{"threshold":r["threshold"],**expected_counts(plan["scores"],plan["labels"],r["threshold"])} for r in actual]
    slow=perf_counter()-t
    if actual!=expected:raise ValueError("row mismatch")
    return {"rows":len(actual),"sweep_seconds":fast,"scan_seconds":slow,
            "sha256":sha256(json.dumps(actual,sort_keys=True).encode()).hexdigest()}


if __name__=="__main__":print(json.dumps(benchmark(),sort_keys=True))
