"""Real Node serialization through BatchReceipt, using synthetic numeric data only."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
from json_decimal_receipt import compare

SOURCE = b'''[{"key":"integer","value":9007199254740993},
{"key":"fraction","value":0.1234567890123456789},
{"key":"underflow","value":1e-400},
{"key":"overflow","value":1e400},
{"key":"exact","value":1.25},
{"key":"spelling","value":42.00}]'''


def replay(batchreceipt):
    batchreceipt = Path(batchreceipt).resolve()
    with tempfile.TemporaryDirectory() as folder:
        root = Path(folder)
        approved = root / 'approved.json'; approved.write_bytes(SOURCE)
        plan = root / 'plan.json'
        plan.write_text(json.dumps({'version':1,'inputs':[
            {'id':name,'artifacts':[{'path':name+'.json','kind':'json'}]}
            for name in ['copy','node']]}), encoding='utf-8')
        script = root / 'produce.cjs'
        script.write_text('''const fs=require('node:fs'),path=require('node:path');
const [src,out]=process.argv.slice(2);const raw=fs.readFileSync(src,'utf8');
fs.writeFileSync(path.join(out,'copy.json'),raw);
fs.writeFileSync(path.join(out,'node.json'),JSON.stringify(JSON.parse(raw)));
''', encoding='utf-8')
        stage = root / 'stage'
        r = subprocess.run([sys.executable,str(batchreceipt),'--contract',str(plan),'--stage',str(stage),
                            '--exact-stage','--','node',str(script),str(approved),'{out}'],
                           capture_output=True,text=True,check=True,timeout=30)
        receipt = json.loads(r.stdout)
        result = []
        for row in receipt['inputs']:
            label = row['id']; after = stage / (label+'.json')
            report = compare(SOURCE.decode(),after.read_text(encoding='utf-8'),'key',['value'])
            result.append({'producer':label,'structural_ok':row['ok'],**report})
        return {'node':subprocess.check_output(['node','--version'],text=True).strip(),
                'structural_exit':r.returncode,'producer_exit':receipt['producer_exit'],
                'approved_unchanged':approved.read_bytes()==SOURCE,'results':result}


if __name__ == '__main__':
    if len(sys.argv) != 2:
        raise SystemExit('usage: python json_decimal_batch_replay.py /path/to/batchreceipt.py')
    print(json.dumps(replay(sys.argv[1]),indent=2))
