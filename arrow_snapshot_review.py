"""Check a captured controlled ownership experiment, not a live memory assertion."""
import argparse
import hashlib
import json
from pathlib import Path
import re

LIMIT=2*1024*1024
DTYPES={"int64","float64"}|{f"{t}64[{u}]" for t in ("datetime","timedelta") for u in ("s","ms","us","ns")}

def sha(raw):return hashlib.sha256(raw).hexdigest()
def read(path):
    with Path(path).open("rb") as f:raw=f.read(LIMIT+1)
    if len(raw)>LIMIT:raise ValueError("input byte budget")
    return raw
def unique(pairs):
    out={}
    for k,v in pairs:
        if k in out:raise ValueError("duplicate key")
        out[k]=v
    return out
def nonfinite(_):raise ValueError("nonfinite")
def load(raw):return json.loads(raw.decode("utf-8"),object_pairs_hook=unique,parse_constant=nonfinite)
def fields(obj,keys):
    if type(obj) is not dict or set(obj)!=set(keys):raise ValueError("unexpected fields")
def integer(x):
    if type(x) is not int or not -2**63<=x<2**63:raise ValueError("signed raw 64-bit word required")
    return x
def words(value,size=None):
    if type(value) is not list or not 1<=len(value)<=10000 or (size is not None and len(value)!=size):raise ValueError("raw word roster mismatch")
    return [integer(x) for x in value]
def review(plan_raw,pin,trace_raw):
    if not re.fullmatch("[0-9a-f]{64}",pin) or sha(plan_raw)!=pin:raise ValueError("unapproved plan")
    p,t=load(plan_raw),load(trace_raw)
    fields(p,("schema","dtype","source","start","stop","source_index","source_word","snapshot_index","snapshot_word"))
    fields(t,("schema","plan_sha256","dtype","shared_source","writeable","source_before","snapshot_before",
              "source_after_change","snapshot_after_change","write_attempted","source_after_write","snapshot_after_write"))
    if p["schema"]!="arrow-owned-plan-v1" or t["schema"]!="arrow-owned-trace-v1" or t["plan_sha256"]!=pin or type(p["dtype"]) is not str or p["dtype"] not in DTYPES:
        raise ValueError("invalid or stale plan")
    source=words(p["source"]);start,stop=integer(p["start"]),integer(p["stop"])
    si,di=integer(p["source_index"]),integer(p["snapshot_index"])
    sv,dv=integer(p["source_word"]),integer(p["snapshot_word"])
    if not (0<=start<=si<stop<=len(source) and 0<=di<stop-start):
        raise ValueError("invalid mutation target")
    snapshot=source[start:stop]
    if source[si]==sv or snapshot[di]==dv or (si==start+di and sv==dv):
        raise ValueError("mutations must be independently distinguishable")
    source_changed=source.copy();source_changed[si]=sv
    snapshot_written=snapshot.copy();snapshot_written[di]=dv
    for name in ("shared_source","writeable","write_attempted"):
        if type(t[name]) is not bool:raise ValueError("explicit observation flags required")
    for name in ("source_before","source_after_change","source_after_write"):words(t[name],len(source))
    for name in ("snapshot_before","snapshot_after_change"):words(t[name],len(snapshot))
    if t["write_attempted"]:
        words(t["snapshot_after_write"],len(snapshot))
    elif t["snapshot_after_write"] is not None:raise ValueError("unexpected write observation")
    checks={"dtype":t["dtype"]==p["dtype"],"initial_source":t["source_before"]==source,
            "initial_snapshot":t["snapshot_before"]==snapshot,"source_mutation_observed":t["source_after_change"]==source_changed,
            "snapshot_isolated":t["snapshot_after_change"]==snapshot,"nonalias":not t["shared_source"],
            "writeable":t["writeable"],"write_observed":t["write_attempted"] and t["snapshot_after_write"]==snapshot_written,
            "source_isolated":t["source_after_write"]==source_changed}
    return {"matches":all(checks.values()),"checks":checks,"plan_sha256":pin,"trace_sha256":sha(trace_raw)}
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("plan");p.add_argument("trace");p.add_argument("--require-plan-sha256",required=True);a=p.parse_args()
    try:r=review(read(a.plan),a.require_plan_sha256,read(a.trace))
    except (OSError,ValueError,TypeError,UnicodeError,RecursionError):
        print(json.dumps({"status":"unavailable"}));return 2
    print(json.dumps(r,sort_keys=True));return int(not r["matches"])
if __name__=="__main__":raise SystemExit(main())
