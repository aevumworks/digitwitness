import json,struct,unittest,subprocess,sys
from pathlib import Path
from spectrum_grid_review import review
from sparse_slice_review import sha
def raw(x):return json.dumps(x,sort_keys=True,separators=(',',':')).encode()
class TestGrid(unittest.TestCase):
 def setUp(self):
    self.payload=struct.pack('<dddddd',1,0,1,0,1,0)
    self.m={"input_length":5,"transform_length":5,"axis":0,"normalization":"backward","sample_rate_hz":8000,"encoding":"complex128-le","payload_sha256":sha(self.payload)}
    self.plan=raw({"schema":"spectrum-grid-plan-v1","metadata":self.m})
    self.pin=sha(self.plan)
 def call(self,overrides=None,inverse=5,payload=None):
    capture=raw({"schema":"spectrum-grid-capture-v1","plan_sha256":self.pin,"metadata":dict(self.m,**(overrides or {})),"inverse_length":inverse})
    return review(self.plan,self.pin,capture,self.payload if payload is None else payload)
 def test_odd_grid(self):
    r=self.call();self.assertTrue(r['matched']);self.assertEqual(r['bin_step_hz'],'1600');self.assertEqual(r['last_bin_hz'],'3200');self.assertFalse(r['nyquist_bin_present'])
 def test_wrong_even_grid_same_bytes(self):
    r=self.call({"transform_length":4},4);self.assertFalse(r['matched']);self.assertTrue(r['checks']['actual_payload_hash']);self.assertFalse(r['checks']['transform_length'])
 def test_observed_default_length(self):self.assertFalse(self.call(inverse=4)['matched'])
 def test_missing_inverse(self):self.assertFalse(self.call(inverse=None)['matched'])
 def test_rate_norm_and_input_length(self):
    for k,v in [('sample_rate_hz',48000),('normalization','ortho'),('input_length',6)]:
        with self.subTest(k=k):self.assertFalse(self.call({k:v})['matched'])
 def test_wrong_payload(self):
    self.assertFalse(self.call(payload=self.payload[:-1])['matched'])
    self.assertFalse(self.call(payload=struct.pack('<dddddd',2,0,1,0,1,0))['matched'])
 def test_invalid_axis_and_bool(self):
    for x in [True,-1,1]:
        with self.assertRaises(ValueError):self.call({'axis':x})
 def test_nan(self):
    self.assertFalse(self.call(payload=struct.pack('<dddddd',float('nan'),0,1,0,1,0))['checks']['finite_bins'])
 def test_even_grid(self):
    self.m.update(input_length=4,transform_length=4);self.plan=raw({"schema":"spectrum-grid-plan-v1","metadata":self.m});self.pin=sha(self.plan)
    r=self.call(inverse=4);self.assertTrue(r['matched']);self.assertTrue(r['nyquist_bin_present']);self.assertEqual(r['last_bin_hz'],'4000')
 def test_cli_examples(self):
    root=Path(__file__).parent
    pin="49adf528ed4e7eeb14415c68f925b16fef914efe1c7b94c58128e7e958e61eb9"
    for route,wanted in [('explicit',0),('default',1)]:
        got=subprocess.run([sys.executable,"-S","-B",str(root/"spectrum_grid_review.py"),str(root/"examples/spectrum-grid-plan.json"),str(root/f"examples/spectrum-grid-{route}.json"),str(root/"examples/spectrum-grid-payload.bin"),"--require-plan-sha256",pin],capture_output=True,text=True)
        self.assertEqual(got.returncode,wanted,got.stdout+got.stderr)
        self.assertIs(json.loads(got.stdout)["matched"],wanted==0)
 def test_plan_pin(self):
    with self.assertRaises(ValueError):review(self.plan,'0'*64,b'{}',self.payload)
if __name__=='__main__':unittest.main()
