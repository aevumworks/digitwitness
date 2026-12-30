"""Check an independently approved axis map against captured numeric tick centers."""
import argparse
import hashlib
import json
import math
from pathlib import Path

SCALES=("linear","log","symlog","asinh","logit")
MAX_BYTES=1_000_000

def number(v):
    if type(v) not in (int,float) or abs(v)>1e100 or not math.isfinite(v):
        raise ValueError("finite bounded numeric value required")
    result=float(v)
    if type(v) is int and result!=v:
        raise ValueError("integer not exactly representable")
    return result

def scaled(scale,x):
    if scale=="linear":return x
    if scale=="log" and x>0:return math.log10(x)
    if scale=="asinh":return math.asinh(x)
    if scale=="logit" and 0<x<1:return math.log10(x/(1-x))
    if scale=="symlog":
        adj=1/(1-1/10)
        return x*adj if abs(x)<=1 else math.copysign(adj+math.log10(abs(x)),x)
    raise ValueError("value outside supported scale domain")

def pair(v):
    if type(v) is not list or len(v)!=2:raise ValueError("pair required")
    return [number(i) for i in v]

def review(plan,observations):
    if type(plan) is not dict or set(plan)!={"scale","parent_limits","display_bounds_px","anchors","tolerance_px"}:
        raise ValueError("plan fields")
    scale=plan["scale"]
    if type(scale) is not str or scale not in SCALES:raise ValueError("unsupported scale")
    limits=pair(plan["parent_limits"])
    pixels=pair(plan["display_bounds_px"])
    tol=number(plan["tolerance_px"])
    u,v=[scaled(scale,x) for x in limits]
    if u==v or not pixels[0]<pixels[1] or not 0<=tol<=10:
        raise ValueError("degenerate bounds or tolerance")
    anchors=plan["anchors"]
    if type(anchors) is not list or not 1<=len(anchors)<=4096:raise ValueError("anchor count")
    targets={};parents=set()
    for anchor in anchors:
        if type(anchor) is not dict or set(anchor)!={"parent_value","secondary_value"}:
            raise ValueError("anchor fields")
        parent=number(anchor["parent_value"]); secondary=number(anchor["secondary_value"])
        if not min(limits)<=parent<=max(limits) or secondary in targets or parent in parents:
            raise ValueError("anchor range or uniqueness")
        parents.add(parent)
        targets[secondary]=pixels[0]+(pixels[1]-pixels[0])*(scaled(scale,parent)-u)/(v-u)
    if type(observations) is not list or len(observations)>4096:raise ValueError("observed ticks")
    found={}
    for observed in observations:
        if type(observed) is not dict or set(observed)!={"secondary_value","center_px"}:
            raise ValueError("observation fields")
        value=number(observed["secondary_value"]); center=number(observed["center_px"])
        if value in found:raise ValueError("duplicate observed tick")
        found[value]=center
    missing=targets.keys()-found.keys();extra=found.keys()-targets.keys()
    errors=[abs(found[k]-targets[k]) for k in targets.keys()&found.keys()]
    mismatched=sum(e>tol for e in errors)
    return {"matched":not missing and not extra and mismatched==0,
            "approved_ticks":len(targets),"observed_ticks":len(found),"missing":len(missing),"extra":len(extra),
            "misaligned":mismatched,"max_error_px":max(errors,default=None),"tolerance_px":tol}

def unique(pairs):
    obj={}
    for key,value in pairs:
        if key in obj:raise ValueError("duplicate JSON member")
        obj[key]=value
    return obj

def load(raw):
    return json.loads(raw.decode("utf-8"),object_pairs_hook=unique,
                      parse_constant=lambda x: (_ for _ in ()).throw(ValueError("nonfinite JSON")))

def read(path):
    with path.open("rb") as f:raw=f.read(MAX_BYTES+1)
    if len(raw)>MAX_BYTES:raise ValueError("file size")
    return raw

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("plan",type=Path);p.add_argument("observed",type=Path)
    p.add_argument("--require-plan-sha256",required=True);args=p.parse_args()
    try:
        plan=read(args.plan)
        if hashlib.sha256(plan).hexdigest()!=args.require_plan_sha256:raise ValueError("approved SHA mismatch")
        result=review(load(plan),load(read(args.observed)))
    except (OSError,ValueError,TypeError,OverflowError,RecursionError) as exc:
        p.exit(2,"axis evidence unavailable\n")
    print(json.dumps(result,sort_keys=True,allow_nan=False))
    return int(not result["matched"])
if __name__=="__main__":raise SystemExit(main())
