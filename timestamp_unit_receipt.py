"""Compare selected signed epoch ticks under an explicit downscaling policy."""
import argparse
import json
import re
from arrow_snapshot_review import read,sha,load,fields
from arrow_temporal_review import word

UNITS={"s":10**9,"ms":10**6,"us":10**3,"ns":1}


def roster(rows):
    if not isinstance(rows,list) or not 1<=len(rows)<=10000:raise ValueError("bounded row roster")
    out={}
    for row in rows:
        fields(row,("id","tick"))
        i=row["id"]
        if not isinstance(i,str) or not re.fullmatch(r"[A-Za-z0-9_.-]{1,100}",i) or i in out:
            raise ValueError("unique row identity")
        out[i]=None if row["tick"] is None else word(row["tick"])
    return out


def analyze(plan,observed):
    fields(plan,("source_unit","target_unit","zone","policy","rows"))
    fields(observed,("unit","zone","rows"))
    src,dst=plan["source_unit"],plan["target_unit"]
    policy=plan["policy"]
    if src not in UNITS or dst not in UNITS or UNITS[src]>=UNITS[dst] or policy not in ("exact","truncate","floor"):
        raise ValueError("explicit downscaling policy")
    if plan["zone"] not in (None,"UTC") or observed["zone"] not in (None,"UTC") or observed["unit"] not in UNITS:
        raise ValueError("bounded timezone and unit declaration")
    divisor=UNITS[dst]//UNITS[src]
    a,b=roster(plan["rows"]),roster(observed["rows"])
    lossy=[];unrepresentable=[];changed=[];null_changed=[]
    for k,v in a.items():
        if v is None:want=None
        else:
            q,rem=divmod(abs(v),divisor)
            if rem:
                lossy.append(k)
                if policy=="exact":unrepresentable.append(k)
            want=v//divisor if policy=="floor" else (-q if v<0 else q)
        if k in b:
            if (b[k] is None)!=(want is None):null_changed.append(k)
            elif b[k]!=want:changed.append(k)
    missing=sorted(a.keys()-b.keys());extra=sorted(b.keys()-a.keys())
    declaration=observed["unit"]==dst and observed["zone"]==plan["zone"]
    return dict(scope="signed_epoch_integer_downscale",matches=declaration and not(
        unrepresentable or changed or null_changed or missing or extra),declaration_matches=declaration,
        policy=policy,discarded_remainder_ids=sorted(lossy),unrepresentable_ids=sorted(unrepresentable),
        changed_ids=sorted(changed),null_changed_ids=sorted(null_changed),missing_ids=missing,extra_ids=extra)


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("plan");p.add_argument("observed")
    p.add_argument("--require-plan-sha256",required=True);a=p.parse_args()
    try:
        raw=read(a.plan)
        if sha(raw)!=a.require_plan_sha256:raise ValueError("plan pin")
        r=analyze(load(raw),load(read(a.observed)))
    except (OSError,ValueError,TypeError,UnicodeError,RecursionError):p.exit(2,"timestamp evidence unavailable\n")
    print(json.dumps(r,sort_keys=True));return int(not r["matches"])


if __name__=="__main__":raise SystemExit(main())
