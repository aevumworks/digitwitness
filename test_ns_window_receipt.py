import hashlib,json,subprocess,sys,tempfile,unittest
from pathlib import Path
from ns_window_receipt import LOW,HIGH,expected_rows,review
ROOT=Path(__file__).parent

class ExactEndpoints(unittest.TestCase):
 def test_direct_comparison_extremes_and_ordinary(self):
  D=86400000000000
  for ticks,far,d in (([LOW,LOW+1,LOW+D],LOW,1),([HIGH,HIGH-1,HIGH-D],HIGH,-1)):
   for closed,expected in [('both',[0,1,2]),('left',[0,1]),('right',[1,2]),('neither',[1])]:
    p={'index_ns':list(map(str,ticks)),'boundary_ns':str(far),'direction':d,'closed':closed};self.assertEqual(expected_rows(p),expected)
  p={'index_ns':[str(HIGH-1),str(HIGH-D)],'boundary_ns':str(HIGH),'direction':-1,'closed':'both'}
  self.assertEqual(review(p,[1])['missing'],[0]);self.assertFalse(review(p,[1])['matches'])
  for v in (str(LOW-1),str(HIGH+1),'1.0',1):
   with self.assertRaises(ValueError):expected_rows({**p,'boundary_ns':v})
 def test_all_captured_native_cases_and_cli(self):
  for name in ('ns-window-223-observed.json','ns-window-312-observed.json'):
   r=json.loads((ROOT/name).read_text());self.assertEqual(len(r['cases']),80)
   for c in r['cases']:
    ticks=r['index_ns'][c['case']];d=1 if int(ticks[-1])>=int(ticks[0]) else -1;p={'index_ns':ticks,'boundary_ns':c['expected_nudge_free_boundary'],'direction':d,'closed':c['closed']}
    self.assertEqual(expected_rows(p),c['expected']);
    if c['stage']=='comparison':self.assertEqual(review(p,c['got'])['matches'],c['expected']==c['got'])
  with tempfile.TemporaryDirectory() as td:
   root=Path(td);a=root/'plan.json';b=root/'observed.json';p={'index_ns':['1','2','3'],'boundary_ns':'1','direction':1,'closed':'both'};a.write_text(json.dumps(p));pin=hashlib.sha256(a.read_bytes()).hexdigest();args=[sys.executable,'-S','-B',str(ROOT/'ns_window_receipt.py'),str(a),str(b),'--require-plan-sha256',pin]
   b.write_text('[0,1,2]');self.assertEqual(subprocess.run(args,capture_output=True).returncode,0);b.write_text('[1,2]');self.assertEqual(subprocess.run(args,capture_output=True).returncode,1);self.assertEqual(subprocess.run(args[:-1]+['0'*64],capture_output=True).returncode,2)
if __name__=='__main__':unittest.main()
