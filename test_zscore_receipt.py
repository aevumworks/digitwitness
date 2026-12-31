import hashlib,json,math,subprocess,sys,tempfile,unittest
from pathlib import Path
from zscore_receipt import expected,review,scaled_scores
ROOT=Path(__file__).resolve().parent
PINS={
 "zscore-117-observed.json":"f83ebb96a21f195f46cfc1dc51db159b6d9f8d005754bd6144ab94361031e1e8",
 "zscore-118-observed.json":"72fd951b7ad2f806e3fee0c3c9931bbdee9ec04c78dc92203573cfa8fbaddab9",
}
def plan(values=(1.,2.,3.),ddof=0):
    return dict(values=[float(v).hex() for v in values],ddof=ddof)
def enc(values):return [float(v).hex() for v in values]

class ZScoreTests(unittest.TestCase):
    def test_known_moments_and_ddof(self):
        p=plan(ddof=1)
        self.assertEqual(expected(p),[-1.0,0.0,1.0])
        self.assertTrue(review(p,enc(scaled_scores(p)))["matched"])
        self.assertFalse(review(p,enc([0,0,0]))["matched"])
        self.assertFalse(review(p,[None,None,None])["matched"])
    def test_extreme_and_near_constant(self):
        for x in ([1e-300,2e-300,4e-300],[-1e308,0,1e308],[1,1+2**-50,1+2**-49]):
            for d in (0,1):
                p=plan(x,d)
                self.assertTrue(review(p,enc(scaled_scores(p)))["matched"])
    def test_invalid(self):
        for p in (plan([1,1]),plan([1,2],2),dict(values=["nan","0x1.0000000000000p+0"],ddof=0)):
            with self.assertRaises(ValueError):expected(p)
        with self.assertRaises(ValueError):review(plan(),["1","2","3"])
    def test_pinned_native_evidence(self):
        for file,pin in PINS.items():
            raw=(ROOT/file).read_bytes();self.assertEqual(hashlib.sha256(raw).hexdigest(),pin)
            r=json.loads(raw);c=r["counts"]
            def total(kind,key):return sum(v[key] for k,v in c.items() if k.startswith(kind+"/"))
            self.assertEqual(total("native","cases"),105)
            self.assertEqual(total("native","wrong"),69)
            self.assertEqual(total("native","all_zero"),27)
            self.assertEqual(total("maxabs_then_native","wrong"),21)
            self.assertEqual(total("power2_pivot","wrong"),0)
            for e in r["examples"]:
                self.assertTrue(review(e["plan"],e["expected"])["matched"])
                self.assertFalse(review(e["plan"],e["native"])["matched"])
                self.assertTrue(review(e["plan"],e["stable"])["matched"])
    def test_cli(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"批准 样本.json";o=Path(d)/"实际 结果.json"
            raw=json.dumps(plan()).encode();p.write_bytes(raw)
            cmd=[sys.executable,"-S","-B",str(ROOT/"zscore_receipt.py"),str(p),str(o),"--plan-sha256",hashlib.sha256(raw).hexdigest()]
            o.write_text(json.dumps(enc(expected(plan()))),encoding="utf8")
            self.assertEqual(subprocess.run(cmd,capture_output=True).returncode,0)
            o.write_text(json.dumps([None]*3),encoding="utf8")
            self.assertEqual(subprocess.run(cmd,capture_output=True).returncode,1)
            p.write_bytes(raw+b" ")
            self.assertEqual(subprocess.run(cmd,capture_output=True).returncode,2)
