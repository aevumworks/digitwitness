"""Compute all distinct exact signed-int64 classifier operating points."""
import argparse
import hashlib
import json
from pathlib import Path


def sweep(plan):
    if not isinstance(plan,dict) or set(plan)!={"scores","labels"}:
        raise ValueError("score/label plan required")
    scores,labels=plan["scores"],plan["labels"]
    if (not isinstance(scores,list) or not isinstance(labels,list)
            or not 1<=len(scores)<=1_000_000 or len(scores)!=len(labels)):
        raise ValueError("aligned bounded score and label lists")
    counts={}
    pos=neg=0
    for score,label in zip(scores,labels):
        if type(score) is not int or not -(2**63)<=score<2**63 or type(label) is not int or label not in (0,1):
            raise ValueError("signed int64 score and binary integer label")
        pair=counts.setdefault(score,[0,0]);pair[label]+=1
        neg+=label==0;pos+=label==1
    if not pos or not neg:raise ValueError("both classes required")
    rows=[{"threshold":"+inf","fp":0,"tp":0}]
    fp=tp=0
    for score in sorted(counts,reverse=True):
        n,p=counts[score];fp+=n;tp+=p
        rows.append({"threshold":str(score),"fp":fp,"tp":tp})
    return {"positives":pos,"negatives":neg,"rows":rows}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("plan");p.add_argument("sha256");a=p.parse_args()
    try:
        raw=Path(a.plan).read_bytes()
        if hashlib.sha256(raw).hexdigest()!=a.sha256:raise ValueError("approved source hash mismatch")
        result=sweep(json.loads(raw))
    except (ValueError,TypeError,OSError) as exc:p.exit(2,f"Unavailable: {exc}\n")
    print(json.dumps(result,sort_keys=True))
