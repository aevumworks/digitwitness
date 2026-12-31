"""Verify a pinned batch of explicitly scoped chart artist observations."""
import argparse,hashlib,json
from pathlib import Path
import streamplot_norm_receipt as norm
import masked_stack_area_receipt as area
import pie_label_receipt as pie
from scalar_table_search import read
MAX_CASES=128
PIE_ARGS={"weights","center","radius","distance","start","ccw","rotate"}
NORM_ARGS={"values","mode","vmin","vmax"}

def rows(items,fields,*,allow_empty=False):
    if type(items) is not list or len(items)>MAX_CASES or (not items and not allow_empty):raise ValueError("bounded chart roster")
    result={}
    for item in items:
        if type(item) is not dict or set(item)!=fields or type(item["id"]) is not str or not 1<=len(item["id"])<=256 or item["id"] in result:
            raise ValueError("unique explicit chart identity required")
        if item["kind"] not in ("stream-norm","stack-area","pie-label"):raise ValueError("unknown chart receipt")
        result[item["id"]]=item
    return result

def prepare(item):
    kind,approval=item["kind"],item["approved"]
    if type(approval) is not dict:raise ValueError("explicit approval mapping required")
    if kind=="stream-norm" and set(approval)==NORM_ARGS:
        norm.expected_bounds(**approval)
        return lambda obs:norm.review(observed=obs,**approval)
    if kind=="stack-area" and set(approval)=={"layers"}:
        area.expected(approval["layers"])
        return lambda obs:area.review(approval["layers"],obs)
    if kind=="pie-label" and set(approval)==PIE_ARGS:
        wanted=pie.expected(**approval)
        return lambda obs:pie.review(wanted,obs)
    raise ValueError("wrong approved chart declaration")

def compare(plan,observed):
    if type(plan) is not dict or set(plan)!={"charts"}:
        raise ValueError("explicit chart plan required")
    wanted=rows(plan["charts"],{"id","kind","approved"})
    actual=rows(observed,{"id","kind","observed"},allow_empty=True)
    checks={id:prepare(item) for id,item in wanted.items()}
    missing=sorted(wanted.keys()-actual.keys());extra=sorted(actual.keys()-wanted.keys())
    result=[]
    for id in sorted(wanted.keys()&actual.keys()):
        if wanted[id]["kind"]!=actual[id]["kind"]:raise ValueError("chart kind differs from approval")
        review=checks[id](actual[id]["observed"])
        result.append({"id":id,"kind":wanted[id]["kind"],"receipt":review})
    return {"accepted":not(missing or extra) and all(r["receipt"]["accepted"] for r in result),
            "expected_charts":len(wanted),"observed_charts":len(actual),
            "missing_ids":missing,"extra_ids":extra,"rows":result}

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("plan",type=Path);p.add_argument("observed",type=Path);p.add_argument("--plan-sha256",required=True);a=p.parse_args()
    try:
        raw,plan=read(a.plan)
        if hashlib.sha256(raw).hexdigest()!=a.plan_sha256:raise ValueError("approved plan pin mismatch")
        _,obs=read(a.observed);r=compare(plan,obs)
    except (ValueError,KeyError,TypeError,OSError,RecursionError,OverflowError):p.exit(2,"chart receipt unavailable\n")
    print(json.dumps(r,sort_keys=True));return int(not r["accepted"])
if __name__=="__main__":raise SystemExit(main())
