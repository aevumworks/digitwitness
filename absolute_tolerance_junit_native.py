"""Generate actual local JUnit reports using tiny known single-assertion tests."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
import pytest
from absolute_tolerance_junit import reconcile
from absolute_tolerance_receipt import read

ROOT=Path(__file__).resolve().parent
PLAN=ROOT/'examples/absolute-tolerance/plan.json'
PIN='7508dcd5600856a77a2172a2cf6bdc479091b21f6d698ceea123aba05dc55e1f'


def study(reports=None):
    plan=read(PLAN,PIN)
    results=[];files={}
    with tempfile.TemporaryDirectory() as d:
        root=Path(d);source=root/'test_measurements.py';planpath=root/'plan.json';planpath.write_bytes(PLAN.read_bytes())
        for label,assertion in [('native','assert row["actual"]==pytest.approx(row["expected"],abs=row["absolute"],rel=0)'),('exact','assert within(row["expected"],row["actual"],row["absolute"])')]:
            source.write_text('import json\nfrom pathlib import Path\nimport pytest\nfrom absolute_tolerance_receipt import within\nrows=json.loads(Path(__file__).with_name("plan.json").read_text())\n@pytest.mark.parametrize("row",rows,ids=[r["id"] for r in rows])\ndef test_measurement(row):\n    '+assertion+'\n')
            report=root/f'{label}.xml'
            env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1','PYTEST_DISABLE_PLUGIN_AUTOLOAD':'1','PYTHONPATH':str(ROOT)+os.pathsep+os.environ.get('PYTHONPATH','')}
            run=subprocess.run([sys.executable,'-B','-m','pytest','-q','-p','no:cacheprovider','--junitxml',str(report),str(source)],cwd=root,env=env,capture_output=True)
            assert run.returncode==1,run.stdout
            raw=report.read_bytes();r=reconcile(plan,raw,'test_measurements','test_measurement')
            assert r['expected_passes']==r['actual_passes']==2
            if label=='native':assert (r['false_accepts'],r['false_rejects'])==(1,1)
            else:assert r['matched']
            files[label+'.xml']=raw
            r.pop('junit_sha256');results.append(dict(route=label,**r))
        unavailable=[]
        # An actual skipped comparison and a successful deselected run
        # cannot substitute for a complete numeric observation roster.
        source.write_text('import json\nfrom pathlib import Path\nimport pytest\nfrom absolute_tolerance_receipt import within\nrows=json.loads(Path(__file__).with_name("plan.json").read_text())\n@pytest.mark.parametrize("row",rows,ids=[r["id"] for r in rows])\ndef test_measurement(row):\n    if row["id"]=="one-unit-away-zero-tolerance": pytest.skip("fixture skip")\n    assert within(row["expected"],row["actual"],row["absolute"])\n')
        for label,extra in [('skipped',[]),('deselected',['-k','exact-equality'])]:
            report=root/f'{label}.xml'
            proc=subprocess.run([sys.executable,'-B','-m','pytest','-q','-p','no:cacheprovider','--junitxml',str(report),*extra,str(source)],cwd=root,env=env,capture_output=True)
            assert proc.returncode==0,proc.stdout
            raw=report.read_bytes()
            try:reconcile(plan,raw,'test_measurements','test_measurement')
            except ValueError:unavailable.append(label)
            else:raise AssertionError('incomplete roster accepted')
            files[label+'.xml']=raw
    if reports is not None:
        dest=Path(reports);dest.mkdir(exist_ok=False)
        for name,data in files.items():
            with (dest/name).open('xb') as f:f.write(data)
    return dict(pytest=pytest.__version__,results=results,unavailable_controls=unavailable)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--reports');a=p.parse_args();print(json.dumps(study(a.reports),sort_keys=True,separators=(',',':')))
