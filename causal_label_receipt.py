"""Audit position-owned causal LM training labels, without training a model."""
import argparse
import json
from pathlib import Path

def review(ids, attention, supervised, labels, eos_id):
    if type(eos_id) is not int or eos_id<0:raise ValueError("explicit EOS ID required")
    if not all(type(x) is list for x in (ids,attention,supervised,labels)) or not 1<=len(ids)<=4096 or not len(ids)==len(attention)==len(supervised)==len(labels):
        raise ValueError("explicit aligned rectangular batches required")
    count=0;differences=[];kinds={"lost_eos":0,"lost_other_target":0,"unexpected_supervision":0,"wrong_target_id":0}
    expected_eos=0
    width=None
    for i,(tokens,mask,supervision,observed) in enumerate(zip(ids,attention,supervised,labels)):
        if not all(type(x) is list for x in (tokens,mask,supervision,observed)) or not 1<=len(tokens)==len(mask)==len(supervision)==len(observed):
            raise ValueError("aligned nonempty rows required")
        if width is None:width=len(tokens)
        if len(tokens)!=width:raise ValueError("rectangular batch required")
        count+=len(tokens)
        if count>1_000_000:raise ValueError("position budget exceeded")
        for j,(tok,att,sup,actual) in enumerate(zip(tokens,mask,supervision,observed)):
            if any(type(x) is not int for x in (tok,att,sup,actual)) or tok<0 or att not in (0,1) or sup not in (0,1) or (sup and not att):
                raise ValueError("explicit integer tokens and masks; padding cannot be supervised")
            expected=tok if sup else -100
            expected_eos+=int(bool(sup and tok==eos_id))
            if actual==expected:continue
            if not sup:kind="unexpected_supervision"
            elif actual==-100:kind="lost_eos" if tok==eos_id else "lost_other_target"
            else:kind="wrong_target_id"
            kinds[kind]+=1
            if len(differences)<30:differences.append({"row":i,"column":j,"kind":kind})
    return {"matches":not any(kinds.values()),"positions":count,"expected_eos_targets":expected_eos,
            "mismatches":kinds,"first_differences":differences}

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('batch',type=Path);a=p.parse_args()
    try:
        if a.batch.stat().st_size>32_000_000:raise ValueError("input exceeds byte budget")
        data=json.loads(a.batch.read_text(encoding='utf8'))
        if type(data) is not dict or set(data)!={'input_ids','attention_mask','supervised_mask','labels','eos_id'}:raise ValueError("explicit independent input and supervision masks required")
        r=review(data['input_ids'],data['attention_mask'],data['supervised_mask'],data['labels'],data['eos_id'])
    except (ValueError,OSError) as e:p.error(str(e))
    print(json.dumps(r));return 0 if r['matches'] else 1

if __name__=='__main__':raise SystemExit(main())
