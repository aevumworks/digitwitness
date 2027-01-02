"""Replay bundled, previously captured native threshold CSV deliveries."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys

ROOT=Path(__file__).resolve().parent


def run():
    manifest=json.loads((ROOT/"manifest.json").read_bytes())
    if len(manifest)!=12:raise ValueError("unexpected delivery roster")
    results=[]
    for entry in manifest:
        source=ROOT/entry["source"]
        actual=ROOT/entry["actual"]
        if hashlib.sha256(source.read_bytes()).hexdigest()!=entry["source_sha256"]:
            raise ValueError("source differs from capture")
        if hashlib.sha256(actual.read_bytes()).hexdigest()!=entry["actual_sha256"]:
            raise ValueError("actual CSV differs from capture")
        r=subprocess.run([sys.executable,"-S","-B",str(ROOT/"classifier_threshold_csv.py"),
                          str(source),entry["source_sha256"],str(actual),"--roster",entry["roster"]],
                         capture_output=True,text=True)
        if r.returncode!=entry["expected_exit"]:raise ValueError(r.stdout+r.stderr)
        results.append({"case":entry["actual"],"exit":r.returncode})
    return {"comparisons":len(results),"accepted":sum(x["exit"]==0 for x in results),
            "rejected":sum(x["exit"]==1 for x in results),"results":results}


if __name__=="__main__":print(json.dumps(run(),sort_keys=True))
