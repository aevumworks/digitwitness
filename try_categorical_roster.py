"""Run a fictional complete-category report trial without pandas or installation."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

ROOT=Path(__file__).resolve().parent
HEADER=b'region,period,row_count,value_count,amount_sum\n'
SOURCE=b'region,period,amount\nNorth,Jan,5\nNorth,Jan,-5\nSouth,Feb,\\N\n'
PLAN=json.dumps({'keys':['region','period'],'amount':'amount','domains':[['North','South'],['Jan','Feb','Mar']]},sort_keys=True).encode()
EXACT=[b'North,Jan,2,2,0\n',b'North,Feb,0,0,\\N\n',b'North,Mar,0,0,\\N\n',b'South,Jan,0,0,\\N\n',b'South,Feb,1,0,\\N\n',b'South,Mar,0,0,\\N\n']

def pin(b):return hashlib.sha256(b).hexdigest()

def trial():
    cases=[]
    with TemporaryDirectory(prefix='category-roster-demo-') as td:
        root=Path(td);source=root/'source.csv';plan=root/'plan.json';source.write_bytes(SOURCE);plan.write_bytes(PLAN)
        def run(name,rows,expected,pin_override=None):
            out=root/(name+'.csv');out.write_bytes(HEADER+b''.join(rows))
            args=[sys.executable,'-S','-B',str(ROOT/'categorical_roster_receipt.py'),str(source),str(out),str(plan),'--require-source-sha256',pin(SOURCE),'--require-plan-sha256',pin_override or pin(PLAN)]
            p=subprocess.run(args,cwd=root,capture_output=True,timeout=30)
            if p.returncode!=expected:raise RuntimeError((name,p.returncode,p.stderr))
            result=json.loads(p.stdout) if p.stdout else None
            cases.append({'case':name,'exit':p.returncode,'missing_groups':len(result['missing_roster_ordinals']) if result else None,'different_groups':len(result['different_groups']) if result else None,'empty_zero_groups':result['reported_empty_zero_groups'] if result else None})
        run('complete_roster',EXACT,0)
        run('missing_unobserved',[EXACT[0],EXACT[4]],1)
        run('unobserved_written_as_zero',[r.replace(b'0,0,\\N',b'0,0,0') for r in EXACT],1)
        wrong=list(EXACT);wrong[4]=b'South,Feb,1,0,0\n';run('missing_amount_written_as_zero',wrong,1)
        run('wrong_approved_plan',EXACT,2,'0'*64)
        if source.read_bytes()!=SOURCE or plan.read_bytes()!=PLAN:raise RuntimeError('source modified')
    return {'demo_ok':True,'checks':len(cases),'inputs_unchanged':True,'cases':cases}

if __name__=='__main__':print(json.dumps(trial(),indent=2,sort_keys=True))
