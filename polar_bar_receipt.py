"""Accept polar bar artifacts without converting missing observations into zeros."""
import math
import re
import argparse,hashlib,json
from pathlib import Path
from scalar_table_search import read

MAX_ROWS=10000
KEYS={"id","theta","width","bottom","height","color"}


def row(value,allow_missing):
    if type(value) is not dict or set(value)!=KEYS:
        raise ValueError("explicit bar row")
    i=value["id"]; color=value["color"]
    if (type(i) is not str or not 1<=len(i)<=128 or type(color) is not str
            or not re.fullmatch("#[0-9a-f]{6}",color)):
        raise ValueError("explicit identity and RGB color")
    t,w,b,h=(value[k] for k in ("theta","width","bottom","height"))
    for k,n in zip(("theta","width","bottom","height"),(t,w,b,h)):
        if k=="height" and n is None and allow_missing:continue
        if type(n) not in (int,float) or not math.isfinite(n):
            raise ValueError("finite bar geometry")
    if (t is None or w is None or b is None or h is None and not allow_missing
            or not 0<=t<=math.tau or not 0<w<=math.tau or b<0 or (h is not None and h<0)):
        raise ValueError("nonnegative radial geometry and bounded angle")
    return value


def rows(values,allow_missing):
    if type(values) is not list or len(values)>MAX_ROWS:
        raise ValueError("bounded bar roster")
    out=[row(v,allow_missing) for v in values]
    if len({v["id"] for v in out})!=len(out):
        raise ValueError("unique row IDs required")
    return out


def prepare(plan):
    approved=rows(plan,True)
    return [v.copy() for v in approved if v["height"] is not None]


def review(plan,observed,atol=1e-12):
    if type(atol) not in (int,float) or not math.isfinite(atol) or not 0<=atol<=1e-6:
        raise ValueError("bounded comparison tolerance")
    expected=prepare(plan);obs=rows(observed,False)
    want={v["id"]:v for v in expected};got={v["id"]:v for v in obs}
    wrong=[]
    for i,v in want.items():
        if i not in got:continue
        g=got[i]
        fields=[k for k in ("theta","width","bottom","height") if abs(g[k]-v[k])>atol]
        if v["color"]!=g["color"]:fields.append("color")
        if fields:wrong.append({"id":i,"fields":fields})
    missing=[i for i in want if i not in got]
    extra=[i for i in got if i not in want]
    ordered=list(want)==list(got)
    return dict(matched=not(missing or extra or wrong) and ordered,missing_ids=missing,extra_ids=extra,
                changed=wrong,order_matches=ordered,excluded_missing_ids=[v["id"] for v in plan if v["height"] is None],
                retained_zero_ids=[v["id"] for v in expected if v["height"]==0])


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("plan",type=Path);p.add_argument("observed",type=Path)
    p.add_argument("--plan-sha256",required=True);a=p.parse_args()
    try:
        raw,plan=read(a.plan)
        if hashlib.sha256(raw).hexdigest()!=a.plan_sha256:raise ValueError("approved plan pin")
        _,obs=read(a.observed);r=review(plan,obs)
    except (ValueError,TypeError,OSError,RecursionError,OverflowError):p.exit(2,"bar evidence unavailable\n")
    print(json.dumps(r,sort_keys=True));return int(not r["matched"])
if __name__=="__main__":raise SystemExit(main())
