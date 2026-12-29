import copy,json,subprocess,sys,tempfile,unittest
from pathlib import Path
from arrow_temporal_review import review
ROOT=Path(__file__).resolve().parent
PLAN=ROOT/"examples"/"arrow-temporal-plan.json"
PIN="7d5a8229bb122abe8b5fb478098c05bcbbac791027bd36b3a24dbc3df5f681f3"
SIDE=ROOT/"examples"/"arrow-temporal-sidecar.json"
OWNED=ROOT/"examples"/"arrow-temporal-owned.json"
class TemporalReviewTest(unittest.TestCase):
    def setUp(self):
        self.raw=PLAN.read_bytes();self.c=json.loads(SIDE.read_bytes())
    def check(self,c):return review(self.raw,PIN,json.dumps(c).encode())
    def test_native(self):
        self.assertEqual(self.check(self.c)["matches"],24)
        r=review(self.raw,PIN,OWNED.read_bytes());self.assertEqual((r["cases"],r["matches"]),(24,6))
    def test_same_count_swapped(self):
        c=copy.deepcopy(self.c);r=c["cases"][0]["result"];r["valid"][:2]=[False,True]
        self.assertEqual(self.check(c)["matches"],23)
    def test_null_payload_unconstrained(self):
        c=copy.deepcopy(self.c);r=c["cases"][0]["result"];r["words"][1]="9223372036854775807"
        self.assertEqual(self.check(c)["matches"],24)
    def test_valid_exact(self):
        c=copy.deepcopy(self.c);r=c["cases"][0]["result"];r["words"][2]="-9223372036854775808"
        self.assertEqual(self.check(c)["matches"],23)
    def test_invalid(self):
        for modify in (lambda c:c.update(plan_sha256="0"*64),lambda c:c["cases"].pop(),lambda c:c["cases"].append(c["cases"][0]),lambda c:c["cases"][0]["result"]["words"].__setitem__(0,-2**63),lambda c:c["cases"][0]["result"]["words"].__setitem__(0,"-0"),lambda c:c["cases"][0]["result"]["valid"].__setitem__(0,1)):
            c=copy.deepcopy(self.c);modify(c)
            with self.assertRaises(ValueError):self.check(c)
    def test_cli(self):
        with tempfile.TemporaryDirectory() as d:
            file=Path(d)/"invalid.json";file.write_text("{}")
            for candidate,expected in ((SIDE,0),(OWNED,1),(file,2)):
                r=subprocess.run([sys.executable,"-S","-B",str(ROOT/"arrow_temporal_review.py"),str(PLAN),str(candidate),"--require-plan-sha256",PIN],capture_output=True,text=True)
                self.assertEqual(r.returncode,expected,r.stderr)
