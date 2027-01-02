"""Exact binary classifier threshold/count acceptance for signed integer scores."""
import argparse
import hashlib
import json
import re
from pathlib import Path


def expected_counts(scores, labels, threshold):
    if (not scores or len(scores)!=len(labels)
            or any(type(s) is not int or not -(2**63)<=s<2**63 for s in scores)
            or any(type(y) is not int or y not in (0,1) for y in labels)
            or set(labels)!={0,1}):
        raise ValueError("aligned signed int64 scores and both binary labels required")
    if threshold=="+inf":picked=[False]*len(scores)
    elif threshold=="-inf":picked=[True]*len(scores)
    elif isinstance(threshold,str) and re.fullmatch(r"-?(?:0|[1-9][0-9]{0,19})",threshold):
        cut=int(threshold)
        picked=[s>=cut for s in scores]
    else:raise ValueError("integer-string threshold or explicit infinity required")
    return {"fp":sum(p and not y for p,y in zip(picked,labels)),
            "tp":sum(p and y for p,y in zip(picked,labels))}


def review(plan, rows):
    if set(plan)!={"scores","labels"} or not isinstance(rows,list):
        raise ValueError("approved scores/labels and reported threshold roster required")
    issues=[]
    for i,row in enumerate(rows):
        if set(row)!={"threshold","fp","tp"} or any(type(row[k]) is not int or row[k]<0 for k in ("fp","tp")):
            raise ValueError("explicit threshold and reported integer counts required")
        expected=expected_counts(plan["scores"],plan["labels"],row["threshold"])
        if expected!={k:row[k] for k in ("fp","tp")}:
            issues.append({"index":i,"threshold":row["threshold"],"expected":expected,
                           "observed":{"fp":row["fp"],"tp":row["tp"]}})
    if not rows:raise ValueError("nonempty observed threshold roster")
    return {"matched":not issues,"checked":len(rows),"issues":issues}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("plan");p.add_argument("plan_sha256");p.add_argument("actual");a=p.parse_args()
    try:
        raw=Path(a.plan).read_bytes()
        if hashlib.sha256(raw).hexdigest()!=a.plan_sha256:raise ValueError("approved source digest mismatch")
        r=review(json.loads(raw),json.loads(Path(a.actual).read_bytes())["rows"])
    except (ValueError,TypeError,KeyError,OSError) as exc:p.exit(2,f"Threshold evidence unavailable: {exc}\n")
    print(json.dumps(r,sort_keys=True))
    raise SystemExit(int(not r["matched"]))
