"""Reconcile a known numeric-only pytest assertion roster with actual JUnit XML."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import xml.etree.ElementTree as ET
from absolute_tolerance_receipt import read,review


def capture(plan,raw,classname,method):
    if len(raw)>16*1024*1024 or b'<!DOCTYPE' in raw.upper() or b'<!ENTITY' in raw.upper():
        raise ValueError('expected bounded ordinary JUnit XML')
    text=raw.decode('utf-8');root=ET.fromstring(text)
    if root.tag not in ('testsuite','testsuites'):raise ValueError('unexpected report type')
    if type(plan) is not list:raise ValueError('expected explicit plan')
    ids=[]
    for row in plan:
        if type(row) is not dict or type(row.get('id')) is not str or not re.fullmatch(r'[A-Za-z0-9_.-]{1,128}',row['id']):
            raise ValueError('unsupported planned ID')
        ids.append(row['id'])
    if not ids or len(set(ids))!=len(ids):raise ValueError('empty or duplicate planned roster')
    expected={f'{method}[{id}]':id for id in ids};seen={};ignored=0
    for case in root.iter('testcase'):
        if case.get('classname')!=classname:ignored+=1;continue
        name=case.get('name')
        if name not in expected or name in seen:raise ValueError('unexpected or duplicate selected testcase')
        states=[child.tag for child in case if child.tag in ('failure','error','skipped')]
        if states not in ([],['failure']):raise ValueError('selected testcase unavailable or ambiguous')
        seen[name]=not states
    if set(seen)!=set(expected):raise ValueError('selected testcase roster incomplete')
    observed=[dict(id=id,accepted=seen[f'{method}[{id}]']) for id in ids]
    return observed,ignored


def reconcile(plan,raw,classname,method):
    actual,ignored=capture(plan,raw,classname,method);r=review(plan,actual)
    r['actual_passes']=sum(x['accepted'] for x in actual)
    r['expected_passes']=r['actual_passes']-r['false_accepts']+r['false_rejects']
    r['ignored_other_class_cases']=ignored;r['junit_sha256']=hashlib.sha256(raw).hexdigest()
    return r


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('plan');p.add_argument('junit');p.add_argument('--plan-sha256',required=True);p.add_argument('--classname',required=True);p.add_argument('--method',default='test_measurement');a=p.parse_args()
    try:
        plan=read(a.plan,a.plan_sha256)
        with Path(a.junit).open('rb') as f:raw=f.read(16*1024*1024+1)
        r=reconcile(plan,raw,a.classname,a.method)
    except (ValueError,TypeError,OSError,ET.ParseError):p.exit(2,'JUnit comparison evidence unavailable\n')
    print(json.dumps(r,sort_keys=True));return int(not r['matched'])
if __name__=='__main__':raise SystemExit(main())
