import random,statistics,unittest
from timetz_window_receipt import expected,review,METHODS
from timetz_mad_receipt import utc_us

class WindowTest(unittest.TestCase):
    def test_exact_seeded(self):
        r=random.Random(11)
        for n in range(3,51,2):
            values=[r.randrange(24*60) for _ in range(n)]
            labels=[f"{v//60:02d}:{v%60:02d}:00Z" for v in values]
            for radius in (1,min(4,(n-1)//2)):
                plan={"labels":labels,"radius":radius}
                oracle={str(i):int(statistics.median(values[i-radius:i+radius+1]))*60_000_000 for i in range(radius,n-radius)}
                self.assertEqual(expected(plan),oracle)
    def test_offsets_and_identity(self):
        plan={"labels":["13:00:00+05:00","06:00:00-03:00","12:30:00+02:00"],"radius":1}
        valid={"1":dict.fromkeys(METHODS,"09:00:00Z")}
        self.assertTrue(review(plan,valid)["matched"])
        valid["1"]["median"]="12:30:00+02:00"
        self.assertFalse(review(plan,valid)["matched"])
        self.assertFalse(review(plan,{})["matched"])
        self.assertFalse(review(plan,{**valid,"5":valid["1"]})["matched"])
    def test_validation(self):
        with self.assertRaises(ValueError):
            expected({"labels":["00:01:00+01:00"]*3,"radius":1})
        with self.assertRaises(ValueError):
            expected({"labels":["09:00:00Z"]*3,"radius":2})
        with self.assertRaises(ValueError):
            review({"labels":["09:00:00Z"]*3,"radius":1},{"1":{"median":"09:00:00Z"}})

    def test_actual_cli_examples(self):
        import hashlib,subprocess,sys
        from pathlib import Path
        root=Path(__file__).resolve().parent
        plan=root/"examples/timetz-window/plan.json"
        pin=hashlib.sha256(plan.read_bytes()).hexdigest()
        for name,code in (("native-normalized",0),("native-direct",1)):
            args=[sys.executable,"-S","-B",str(root/"timetz_window_receipt.py"),str(plan),str(plan.parent/(name+".json")),"--plan-sha256",pin]
            self.assertEqual(subprocess.run(args,capture_output=True).returncode,code)
            self.assertEqual(subprocess.run(args[:-1]+["0"*64],capture_output=True).returncode,2)
