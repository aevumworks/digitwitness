import json,hashlib
from pathlib import Path
import unittest
from masked_stack_area_receipt import expected,review
class MaskedStackAreaTests(unittest.TestCase):
    def test_gap_and_valid_zero(self):
        layers=[[1,0,None,3],[2,2,2,2]]
        paths=expected(layers)
        self.assertEqual(paths[0],[[(0,0),(0,1),(1,0)],[(3,0),(3,3)]])
        self.assertEqual(paths[1],[[(0,1),(0,3),(1,0),(1,2)],[(3,3),(3,5)]])
        self.assertTrue(review(layers,paths)["accepted"])
        # Same vertices but a single path connects across the missing x=2.
        corrupted=[paths[0][:],paths[1][:]]
        corrupted[0]=[paths[0][0]+paths[0][1]]
        self.assertEqual(review(layers,corrupted)["affected_layers"],[0])
    def test_mask_dependency_not_global_for_lower_layers(self):
        layers=[[1,2,3],[1,None,1],[2,2,2]]
        paths=expected(layers)
        self.assertEqual([len(p) for p in paths],[1,2,2])
        self.assertFalse(review(layers,[paths[0],paths[0],paths[2]])["accepted"])
    def test_invalid_data(self):
        for v in ([],[[1],[1,2]],[[-1]],[[float("nan")]]):
            with self.assertRaises(ValueError):expected(v)
        with self.assertRaises(ValueError):review([[1]],[[[(float("nan"),0)]]])
    def test_native_captures(self):
        for tag,version in (("3108","3.10.8"),("3112","3.11.2")):
            raw=(Path(__file__).parent/f"masked-stack-area-{tag}-observed.json").read_bytes()
            self.assertEqual(hashlib.sha256(raw).hexdigest(),{"3108":"e914d4c429b02055d011ce7b5d3df9374f86bfcaee6910fe7857e138a71ac2e8","3112":"f48d09acea5b55308ce584c544a3936f9821866ae7a9147f158e71bfa610cc03"}[tag])
            d=json.loads(raw)
            self.assertEqual(d["matplotlib"],version)
            self.assertEqual(d["summary"]["masked"],{"affected_layers":24,"plots":12,"wrong":10})
            for route in ("nan","manual"):self.assertEqual(d["summary"][route],{"affected_layers":0,"plots":12,"wrong":0})
            for row in d["examples"]:self.assertEqual(review(row["approved"],row["observed"]),row["receipt"])
