"""Compare active token outputs in a declared padded batch against independent single rows."""
import argparse
import hashlib
import json
from pathlib import Path
from causal_prefix_receipt import number


def tokens(values):
    if type(values) is not list or not 1<=len(values)<=1024 or any(type(x) is not int or not 0<=x<2**32 for x in values):
        raise ValueError("bounded token sequence")
    return values


def index(rows,keys,allow_empty=False):
    if type(rows) is not list or not (0 if allow_empty else 1)<=len(rows)<=128:raise ValueError("bounded row roster")
    result={}
    for row in rows:
        if type(row) is not dict or set(row)!=set(keys) or type(row["id"]) is not str or not row["id"] or len(row["id"])>128 or row["id"] in result:
            raise ValueError("unique explicit row")
        result[row["id"]]=row
    return result


def mask(values,length):
    if type(values) is not list or len(values)!=length or any(type(x) is not int or x not in (0,1) for x in values) or not any(values):
        raise ValueError("explicit nonempty binary mask")
    return values


def vectors(value,n,features):
    if type(value) is not list or len(value)!=n or any(type(row) is not list or len(row)!=features for row in value):
        raise ValueError("output matrix shape differs")
    return [[number(x) for x in row] for row in value]


def review(plan,actual):
    if type(plan) is not dict or set(plan)!={"atol","features","rows"} or type(actual) is not dict or set(actual)!={"standalone","batch"}:
        raise ValueError("explicit plan and paired output rosters")
    tol=number(plan["atol"]);features=plan["features"]
    if tol<0 or type(features) is not int or not 1<=features<=256:raise ValueError("bounded output contract")
    approved=index(plan["rows"],("id","tokens","mask"))
    singles=index(actual["standalone"],("id","tokens","vectors"),True)
    batch=index(actual["batch"],("id","tokens","requested_mask","vectors"),True)
    widths=set();cells=0;results=[]
    for ident,row in approved.items():
        padded=tokens(row["tokens"]);active=mask(row["mask"],len(padded))
        widths.add(len(padded))
        positions=[i for i,x in enumerate(active) if x]
        wanted=[padded[i] for i in positions]
        cells+=(len(padded)+len(wanted))*features
        if cells>2_000_000:raise ValueError("cell budget")
        single=singles.pop(ident,None);received=batch.pop(ident,None)
        if single is None or received is None:
            results.append({"id":ident,"status":"missing"});continue
        if tokens(single["tokens"])!=wanted or tokens(received["tokens"])!=padded or mask(received["requested_mask"],len(padded))!=active:
            results.append({"id":ident,"status":"input_different"});continue
        a=vectors(single["vectors"],len(wanted),features);b=vectors(received["vectors"],len(padded),features)
        first=None;max_delta=number(0)
        for j,i in enumerate(positions):
            for k,(x,y) in enumerate(zip(a[j],b[i])):
                d=abs(x-y);max_delta=max(max_delta,d)
                if d>tol and first is None:first={"active_ordinal":j,"batch_position":i,"feature":k}
        results.append({"id":ident,"status":"different" if first is not None else "match",
                        "active_count":len(positions),"first_changed":first,"max_delta":str(max_delta)})
    if len(widths)!=1:raise ValueError("rectangular approved batch")
    return {"matched":not singles and not batch and all(r["status"]=="match" for r in results),
            "extra_standalone":sorted(singles),"extra_batch":sorted(batch),"rows":results}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("plan",type=Path);p.add_argument("actual",type=Path)
    p.add_argument("--plan-sha256",required=True);a=p.parse_args()
    def read(path):
        with path.open("rb") as f:raw=f.read(8*1024*1024+1)
        if len(raw)>8*1024*1024:raise ValueError("byte budget")
        return raw
    def unique(pairs):
        r={}
        for k,v in pairs:
            if k in r:raise ValueError("duplicate JSON member")
            r[k]=v
        return r
    def invalid(_):raise ValueError("invalid number")
    try:
        raw=read(a.plan)
        if hashlib.sha256(raw).hexdigest()!=a.plan_sha256:raise ValueError("plan SHA mismatch")
        load=lambda b:json.loads(b,parse_float=str,parse_constant=invalid,object_pairs_hook=unique)
        r=review(load(raw),load(read(a.actual)))
    except (ValueError,TypeError,OSError,RecursionError):p.exit(2,"padding evidence unavailable\n")
    print(json.dumps(r,sort_keys=True));return int(not r["matched"])


if __name__=="__main__":
    raise SystemExit(main())
