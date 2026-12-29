"""No-install trial: pinned native normalization cannot validate the raw lexeme."""
import hashlib,json,subprocess,sys,tempfile
from pathlib import Path
from datetime import datetime,timezone
ROOT=Path(__file__).resolve().parent;CAPTURE='5157be3307aeea7d18f239b61f1cba5d2a58fdf91cb2b8ecbbc211220be58b88'

def run():
    sha=lambda b:hashlib.sha256(b).hexdigest();dump=lambda x:json.dumps(x,sort_keys=True,separators=(',',':')).encode()
    captured=(ROOT/'openai-datetime-offset-observed.json').read_bytes()
    if sha(captured)!=CAPTURE:raise ValueError('pinned native capture changed')
    item=json.loads(captured)['examples']['sdk_parser'];bad=item['input'];normalized=item['output'];value=datetime.fromisoformat(normalized)
    valid=normalized;compact=valid[:-3]+valid[-2:]
    def record(i,literal):return {'id':i,'source_sha256':sha(literal.encode('ascii')),'offset_minutes':int(value.utcoffset().total_seconds()//60),'utc':value.astimezone(timezone.utc).isoformat()}
    a={'events':[{'id':'a','literal':valid},{'id':'b','literal':compact}]};raw=dump(a);pin=sha(raw);actual={'plan_sha256':pin,'events':[record('a',valid),record('b',compact)]}
    badraw=dump({'events':[{'id':'a','literal':bad}]});badpin=sha(badraw);badout={'plan_sha256':badpin,'events':[record('a',bad)]}
    wrongsource={'plan_sha256':pin,'events':[record('a',compact),record('b',valid)]}
    wrongoffset=dict(actual,events=[dict(actual['events'][0],offset_minutes=0),actual['events'][1]])
    wronginstant=dict(actual,events=[dict(actual['events'][0],utc='2026-01-01T00:00:00+00:00'),actual['events'][1]])
    cases=[('valid',raw,actual,pin,0),('reordered',raw,dict(actual,events=actual['events'][::-1]),pin,0),('normalized_invalid',badraw,badout,badpin,2),('same_instant_wrong_source',raw,wrongsource,pin,1),('wrong_offset_only',raw,wrongoffset,pin,1),('wrong_instant',raw,wronginstant,pin,1),('missing',raw,dict(actual,events=actual['events'][:1]),pin,1),('duplicate',raw,dict(actual,events=actual['events']+actual['events'][:1]),pin,2),('stale_plan',raw,actual,'0'*64,2),('stale_observation',raw,dict(actual,plan_sha256='0'*64),pin,2)]
    outcomes={}
    with tempfile.TemporaryDirectory() as td:
        p,f=Path(td)/'plan.json',Path(td)/'observed.json'
        for name,plan,out,pin_arg,want in cases:
            observed=dump(out);p.write_bytes(plan);f.write_bytes(observed)
            r=subprocess.run([sys.executable,'-S','-B',str(ROOT/'offset_admission_receipt.py'),str(p),str(f),'--require-plan-sha256',pin_arg],capture_output=True,text=True)
            assert r.returncode==want and p.read_bytes()==plan and f.read_bytes()==observed,(name,r.returncode,r.stderr)
            report=json.loads(r.stdout) if want<2 else None
            outcomes[name]={'exit':r.returncode,'matched':report['matched'] if report else None,'wrong_source':report['wrong_source'] if report else None,'wrong_offset':report['wrong_offset'] if report else None,'wrong_instant':report['wrong_instant'] if report else None}
    return {'capture_sha256':CAPTURE,'outcomes':outcomes}
if __name__=='__main__':print(json.dumps(run(),sort_keys=True,indent=2))
