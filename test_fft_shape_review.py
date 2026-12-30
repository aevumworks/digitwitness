import copy,json,unittest
from pathlib import Path
from fft_shape_review import review
ROOT=Path(__file__).resolve().parent/"examples"
PIN="73d27a5c84dd0ea8a72ef524079325b27a9e2d0d7c67b6a4dff02b34d5386c61"
class FFTReviewTest(unittest.TestCase):
    def setUp(self):
        self.p=(ROOT/"fft-destination-plan.json").read_bytes();self.c=json.loads((ROOT/"fft-destination-235-copy.json").read_bytes())
    def check(self,c):return review(self.p,PIN,json.dumps(c).encode())
    def test_native(self):
        for v,correct in (("235",22),("260",28)):
            for route,want in (("correct",correct),("wrong",0),("copy",28)):
                self.assertEqual(review(self.p,PIN,(ROOT/f"fft-destination-{v}-{route}.json").read_bytes())["matches"],want)
    def test_different(self):
        for modify in (lambda x:x.update(same_buffer=False),lambda x:x.update(buffer_equal_reference=False),lambda x:x.update(dtype="complex64"),lambda x:x.update(buffer_shape=[4,4,4])):
            c=copy.deepcopy(self.c);modify(c["cases"][0]);self.assertEqual(self.check(c)["matches"],27)
    def test_invalid(self):
        for modify in (lambda x:x.update(plan_sha256="0"*64),lambda x:x["cases"].pop(),lambda x:x["cases"].append(x["cases"][0]),lambda x:x["cases"][0].update(same_buffer=1)):
            c=copy.deepcopy(self.c);modify(c)
            with self.assertRaises(ValueError):self.check(c)
