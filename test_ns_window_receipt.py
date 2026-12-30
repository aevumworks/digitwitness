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
 def test_monotone_range_and_difference_against_sets(self):
  import itertools
  for direction in (-1,1):
   ticks=[direction*x for x in (1,3,7,10,18)]
   for boundary in range(-1,18):
    for closed in ('left','right','both','neither'):
     far=direction*boundary;near=ticks[-1]
     p={'index_ns':list(map(str,ticks)),'boundary_ns':str(far),'direction':direction,'closed':closed}
     want=[i for i,x in enumerate(ticks) if (x-far)*direction>0 or x==far and closed in ('left','both')]
     if closed not in ('right','both') and want and want[-1]==4:want.pop()
     for n in range(6):
      for observed in itertools.combinations(range(5),n):
       report=review(p,list(observed))
       self.assertEqual(report['expected'],want)
       self.assertEqual(report['missing'],sorted(set(want)-set(observed)))
       self.assertEqual(report['unexpected'],sorted(set(observed)-set(want)))
       self.assertEqual(report['matches'],want==list(observed))
   for bad in ([0,0],[1,0],[False],[5],[-1]):
    with self.assertRaises(ValueError):review(p,bad)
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
