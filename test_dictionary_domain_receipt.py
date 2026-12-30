import hashlib,json,subprocess,sys,tempfile,unittest
from pathlib import Path
from dictionary_domain_receipt import review

ROOT=Path(__file__).resolve().parent
def raw(d):return json.dumps(d,sort_keys=True).encode()
BASE={"domain":["medium","low","high","unused"],"ordered":True,"values":["medium","high",None,"medium","low"]}
class DomainReceiptTests(unittest.TestCase):
    def test_exact_domain_order_and_values_are_separate(self):
        approved=raw(BASE);pin=hashlib.sha256(approved).hexdigest()
        self.assertTrue(review(approved,approved,pin)["matched"])
        scenarios=[({**BASE,"domain":["medium","high","low"]},"domain_matches"),
                   ({**BASE,"ordered":False},"ordered_flag_matches"),
                   ({**BASE,"values":BASE["values"][::-1]},"decoded_rows_match")]
        for d,field in scenarios:
            r=review(approved,raw(d),pin)
            self.assertFalse(r["matched"]);self.assertFalse(r[field])
        self.assertFalse(review(approved,raw({**BASE,"domain":None,"ordered":None}),pin)["matched"])
        for bad in ({**BASE,"domain":["medium","high"]},{**BASE,"ordered":1},{**BASE,"values":[True]}):
            with self.assertRaises(ValueError):review(approved,raw(bad),pin)
        with tempfile.TemporaryDirectory(prefix="类别 verify ") as td:
            p=Path(td)/"a.json";q=Path(td)/"b.json";p.write_bytes(approved);q.write_bytes(approved)
            cmd=[sys.executable,"-S","-B",str(ROOT/"dictionary_domain_receipt.py"),str(p),str(q),"--require-approved-sha256",pin]
            self.assertEqual(subprocess.run(cmd,capture_output=True).returncode,0)
            q.write_bytes(raw({**BASE,"ordered":False}))
            self.assertEqual(subprocess.run(cmd,capture_output=True).returncode,1)
            self.assertEqual(subprocess.run(cmd[:-1]+["0"*64],capture_output=True).returncode,2)
    def test_captured_native_summary(self):
        d=json.loads((ROOT/"arrow-dictionary-domain-observed.json").read_text())
        self.assertEqual(len(d["cases"]),8);self.assertTrue(all(c["decoded_rows_match"] for c in d["cases"]))
        self.assertEqual(sum(c["matched"] for c in d["cases"]),2)
        self.assertEqual(sum(c["source_sort"]!=c["observed_sort"] for c in d["cases"]),6)
if __name__=="__main__":unittest.main()
