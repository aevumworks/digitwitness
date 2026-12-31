import hashlib,json,subprocess,sys,tempfile,unittest
from pathlib import Path
from ordered_table_receipt import review
class TableTests(unittest.TestCase):
    def setUp(self):
        self.plan={'key':'a','columns':[{'name':'a','kind':'string'},{'name':'b','kind':'int64'}],'rows':[['x',3],['y',8]]};self.actual={k:self.plan[k] for k in ('columns','rows')}
    def test_extra_column_is_not_an_order_or_value_failure(self):
        r=review(self.plan,{'columns':self.actual['columns']+[{'name':'maintain_order','kind':'bool'}],'rows':[['x',3,True],['y',8,True]]})
        self.assertFalse(r['matched']);self.assertEqual(r['extra_columns'],['maintain_order']);self.assertTrue(r['row_order_matches']);self.assertTrue(r['shared_compatible_values_match'])
        self.assertTrue(review(self.plan,self.actual)['matched'])
    def test_order_membership_values_and_kind_distinct(self):
        r=review(self.plan,{**self.actual,'rows':self.actual['rows'][::-1]});self.assertTrue(r['schema_matches']);self.assertTrue(r['row_membership_matches']);self.assertFalse(r['row_order_matches'])
        r=review(self.plan,{**self.actual,'rows':[['x',3],['z',8]]});self.assertFalse(r['row_membership_matches'])
        r=review(self.plan,{**self.actual,'rows':[['x',4],['y',8]]});self.assertEqual(r['wrong_shared_cells'],[{'key':'x','column':'b'}])
        r=review(self.plan,{**self.actual,'rows':[['x',3],['x',8]]});self.assertEqual(r['duplicate_keys'],1);self.assertIsNone(r['shared_compatible_values_match'])
        r=review(self.plan,{'columns':[{'name':'a','kind':'string'},{'name':'b','kind':'bool'}],'rows':[['x',True],['y',False]]});self.assertEqual(r['changed_kinds'],['b']);self.assertFalse(r['matched'])
        with self.assertRaises(ValueError):review(self.plan,{**self.actual,'rows':[['x',True],['y',8]]})
    def test_cli_pin_and_preserves_inputs(self):
        with tempfile.TemporaryDirectory() as d:
            a=Path(d)/'approved.json';b=Path(d)/'actual.json';a.write_text(json.dumps(self.plan));pin=hashlib.sha256(a.read_bytes()).hexdigest()
            for obs,h,code in ((self.actual,pin,0),({**self.actual,'rows':self.actual['rows'][::-1]},pin,1),(self.actual,'0'*64,2)):
                b.write_text(json.dumps(obs));before=(a.read_bytes(),b.read_bytes());r=subprocess.run([sys.executable,'-S','-B','ordered_table_receipt.py',str(a),str(b),'--plan-sha256',h],capture_output=True);self.assertEqual(r.returncode,code,r.stderr);self.assertEqual(before,(a.read_bytes(),b.read_bytes()))
