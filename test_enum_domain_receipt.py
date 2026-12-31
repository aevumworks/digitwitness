import hashlib,json,subprocess,sys,tempfile,unittest
from pathlib import Path
from enum_domain_receipt import review
class EnumDomainTests(unittest.TestCase):
    def setUp(self):self.plan=[{'query_id':'q0','domain':'order','member':'open'},{'query_id':'q1','domain':'ticket','member':'open'}]
    def test_same_member_different_domain_is_discrepancy(self):
        bad=[self.plan[0],{**self.plan[1],'domain':'order'}];r=review(self.plan,bad)
        self.assertFalse(r['matched']);self.assertTrue(r['wrong_results'][0]['member_matches']);self.assertFalse(r['wrong_results'][0]['domain_matches']);self.assertTrue(review(self.plan,self.plan)['matched'])
    def test_order_missing_null_and_invalid(self):
        self.assertFalse(review(self.plan,self.plan[::-1])['query_order_matches']);self.assertEqual(review(self.plan,[])['missing'],['q0','q1'])
        r=review(self.plan,[self.plan[0],{**self.plan[1],'member':None,'domain':None}]);self.assertFalse(r['matched'])
        with self.assertRaises(ValueError):review(self.plan,[self.plan[0],self.plan[0]])
        with self.assertRaises(ValueError):review(self.plan,[{**self.plan[0],'domain':None}])
    def test_cli_plan_pin_and_readonly(self):
        with tempfile.TemporaryDirectory() as d:
            a=Path(d)/'plan.json';b=Path(d)/'actual.json';a.write_text(json.dumps(self.plan));pin=hashlib.sha256(a.read_bytes()).hexdigest()
            for obs,h,code in ((self.plan,pin,0),(self.plan[:1],pin,1),(self.plan,'0'*64,2)):
                b.write_text(json.dumps(obs));before=(a.read_bytes(),b.read_bytes());r=subprocess.run([sys.executable,'-S','-B','enum_domain_receipt.py',str(a),str(b),'--plan-sha256',h],capture_output=True);self.assertEqual(r.returncode,code,r.stderr);self.assertEqual(before,(a.read_bytes(),b.read_bytes()))
