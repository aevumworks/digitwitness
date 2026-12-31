import hashlib,json,unittest
from event_log_receipt import review
class TestEventLog(unittest.TestCase):
    def setUp(self):
        self.rows=[{'id':'01','type':'build','payload':{'steps':[1,None],'count':1}},{'id':'02','type':'ready','payload':{'label':'ok'}}]
        self.source=b'\n'.join(json.dumps(r).encode() for r in self.rows)
    def check(self,policy='strict'):
        return review(self.source,json.dumps(self.rows).encode(),hashlib.sha256(self.source).hexdigest(),'payload',policy)
    def test_exact_and_order(self):
        self.assertTrue(self.check()['matched'])
        self.rows.reverse();self.assertEqual(self.check()['order_changes'],[0,1])
    def test_loss(self):
        self.rows.pop();self.assertEqual(self.check()['missing'],[1])
    def test_type_and_value(self):
        self.rows[0]['type']='ready';self.rows[0]['payload']['count']=True
        self.assertEqual(self.check()['type_changes'],[0]);self.assertEqual(self.check()['payload_changes'],[0])
    def test_null_policy(self):
        self.rows[1]['payload']['count']=None
        self.assertFalse(self.check()['matched']);self.assertTrue(self.check('null-is-absent')['matched'])
        self.rows[0]['payload']['steps']=[1];self.assertFalse(self.check('null-is-absent')['matched'])
    def test_unicode_line_separator(self):
        self.rows[0]['payload']['text']='first\u2028second'
        self.source=b'\n'.join(json.dumps(r,ensure_ascii=False).encode() for r in self.rows)+b'\n'
        self.assertTrue(self.check()['matched'])
    def test_invalid(self):
        self.rows[1]['id']='01'
        with self.assertRaises(ValueError):self.check()
if __name__=='__main__':unittest.main()
