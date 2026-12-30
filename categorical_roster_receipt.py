"""Compare an explicit categorical report roster with source rows and integer totals."""
import argparse
import csv
import hashlib
import itertools
import json
import math
from pathlib import Path
import re

from grouped_integer_receipt import MAX_ROWS, NULL, TOTAL, COUNT, integer, read
from grouped_integer_table import FIELDS, parser, policy, source_table, key_tuple


def parse_plan(data):
    if len(data)>65536:raise ValueError("plan size")
    def unique(pairs):
        result={}
        for k,v in pairs:
            if k in result:raise ValueError("duplicate plan field")
            result[k]=v
        return result
    p=json.loads(data,object_pairs_hook=unique)
    if not isinstance(p,dict) or set(p)!={'keys','amount','domains'}:raise ValueError("explicit roster plan")
    keys,amount,domains=p['keys'],p['amount'],p['domains']
    if not isinstance(keys,list) or not isinstance(amount,str) or not isinstance(domains,list) or len(keys)!=len(domains):raise ValueError("invalid plan")
    policy(keys,amount)
    for domain in domains:
        if (not isinstance(domain,list) or not 1<=len(domain)<=1000 or any(not isinstance(x,str) or not 1<=len(x)<=256 or x==NULL or '\x00' in x for x in domain) or len(set(domain))!=len(domain)):
            raise ValueError("invalid category domain")
    if math.prod(map(len,domains))>10000:raise ValueError("explicit roster budget")
    return keys,amount,domains


def require_pin(data,pin):
    if not isinstance(pin,str) or not re.fullmatch(r'[0-9a-f]{64}',pin) or hashlib.sha256(data).hexdigest()!=pin:raise ValueError("approved digest mismatch")


def review(source,summary,plan_raw,source_pin,plan_pin):
    require_pin(source,source_pin);require_pin(plan_raw,plan_pin)
    keys,amount,domains=parse_plan(plan_raw)
    actual,n=source_table(source,keys,amount)
    expect={k:actual.get(k,(0,0,None)) for k in itertools.product(*domains)}
    if actual.keys()-expect.keys():raise ValueError("source key outside approved roster")
    it=parser(summary)
    if next(it,None)!=[*keys,*FIELDS]:raise ValueError("exact summary header")
    got={}
    for index,row in enumerate(it,1):
        if index>10000 or len(row)!=len(keys)+3:raise ValueError("summary row budget/schema")
        k=key_tuple(row[:len(keys)])
        if k in got:raise ValueError("duplicate group")
        count,valid=integer(row[-3],COUNT),integer(row[-2],COUNT)
        if not 0<=valid<=count<=MAX_ROWS:raise ValueError("summary count bounds")
        got[k]=(count,valid,None if row[-1]==NULL else integer(row[-1],TOTAL))
    missing=[];different=[]
    for i,(k,v) in enumerate(expect.items()):
        if k not in got:missing.append(i);continue
        fields=[f for f,x,y in zip(FIELDS,v,got[k]) if x!=y]
        if fields:different.append({'roster_ordinal':i,'fields':fields})
    extra=len(got.keys()-expect.keys())
    return {'matched':not(missing or different or extra),'source_sha256':source_pin,'plan_sha256':plan_pin,'summary_sha256':hashlib.sha256(summary).hexdigest(),
            'source_rows':n,'expected_groups':len(expect),'reported_groups':len(got),'missing_roster_ordinals':missing,'different_groups':different,'unexpected_groups':extra,
            'empty_expected_groups':sum(v[0]==0 for v in expect.values()),'reported_empty_zero_groups':sum(v[0]==0 and v[2]==0 for v in got.values())}


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('source',type=Path);p.add_argument('summary',type=Path);p.add_argument('plan',type=Path);p.add_argument('--require-source-sha256',required=True);p.add_argument('--require-plan-sha256',required=True);a=p.parse_args()
    try:r=review(read(a.source),read(a.summary),read(a.plan),a.require_source_sha256,a.require_plan_sha256)
    except (OSError,ValueError,TypeError,KeyError,csv.Error,RecursionError):p.exit(2,'categorical roster evidence unavailable\n')
    print(json.dumps(r,sort_keys=True));return int(not r['matched'])
if __name__=='__main__':raise SystemExit(main())
