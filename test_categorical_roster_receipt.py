import csv,hashlib,io,json,importlib.util,subprocess,sys,tempfile
from pathlib import Path
import unittest
from categorical_roster_receipt import review

def encode(header,rows):
 b=io.StringIO(newline='');w=csv.writer(b,lineterminator='\n');w.writerow(header);w.writerows(rows);return b.getvalue().encode()
def pin(x):return hashlib.sha256(x).hexdigest()
def verify(domains,rows,got):
 p=json.dumps({'keys':['region','period'],'amount':'amount','domains':domains}).encode();a=encode(['region','period','amount'],[(x,y,r'\N' if v is None else v) for x,y,v in rows]);b=encode(['region','period','row_count','value_count','amount_sum'],[(*k,v[0],v[1],r'\N' if v[2] is None else v[2]) for k,v in got.items()]);return review(a,b,p,pin(a),pin(p))

class Roster(unittest.TestCase):
 def test_empty_and_real_zero_are_different(self):
  rows=[('A','Jan',5),('A','Jan',-5),('B','Jan',None)];d=[['A','B'],['Jan','Feb']];good={('A','Jan'):(2,2,0),('A','Feb'):(0,0,None),('B','Jan'):(1,0,None),('B','Feb'):(0,0,None)}
  self.assertTrue(verify(d,rows,good)['matched']);bad=dict(good);bad[('A','Feb')]=(0,0,0);r=verify(d,rows,bad);self.assertFalse(r['matched']);self.assertEqual(r['reported_empty_zero_groups'],1);self.assertEqual(r['different_groups'],[{'roster_ordinal':1,'fields':['amount_sum']}]);del bad[('B','Feb')];self.assertEqual(verify(d,rows,bad)['missing_roster_ordinals'],[3])
  with self.assertRaises(ValueError):verify(d,[('C','Jan',1)],good)
 def test_cli_explicit_plan_and_source_pins(self):
  with tempfile.TemporaryDirectory() as tmp:
   root=Path(tmp);a=root/'source.csv';b=root/'summary.csv';p=root/'plan.json'
   a.write_bytes(b'region,period,amount\nA,Jan,0\n');p.write_text(json.dumps({'keys':['region','period'],'amount':'amount','domains':[['A'],['Jan','Feb']]}))
   args=[sys.executable,'-S','-B',str(Path(__file__).with_name('categorical_roster_receipt.py')),str(a),str(b),str(p),'--require-source-sha256',pin(a.read_bytes()),'--require-plan-sha256',pin(p.read_bytes())]
   b.write_bytes(b'region,period,row_count,value_count,amount_sum\nA,Jan,1,1,0\nA,Feb,0,0,\\N\n')
   self.assertEqual(subprocess.run(args,capture_output=True).returncode,0)
   b.write_bytes(b'region,period,row_count,value_count,amount_sum\nA,Jan,1,1,0\nA,Feb,0,0,0\n')
   self.assertEqual(subprocess.run(args,capture_output=True).returncode,1)
   self.assertEqual(subprocess.run(args[:-1]+['0'*64],capture_output=True).returncode,2)

@unittest.skipUnless(importlib.util.find_spec('pandas'),'requires pandas native producer')
class NativeRoster(unittest.TestCase):
 def test_native_matrix(self):
  import pandas as pd
  from categorical_roster_replay import run,oracle,fixtures
  n=0
  for domains,rows in fixtures():
   expect=oracle(domains,rows)
   for mode in ('default','observed','full','explicit_roster'):
    got=run(domains,rows,mode);r=verify(domains,rows,got);self.assertEqual(r['matched'],got==expect)
    if mode=='explicit_roster':self.assertTrue(r['matched'])
    n+=1
  self.assertEqual(n,24)
if __name__=='__main__':unittest.main()
