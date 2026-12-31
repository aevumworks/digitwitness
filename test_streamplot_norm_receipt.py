import json,hashlib
from pathlib import Path
import unittest
from streamplot_norm_receipt import expected_bounds,review
class StreamNormTests(unittest.TestCase):
    def test_independent_field_and_partial_bounds(self):
        self.assertEqual(expected_bounds([2,4,8]),(2,8))
        self.assertEqual(expected_bounds([2,4,8],mode="log",vmin=1),(1,8))
        self.assertEqual(expected_bounds([2,4,8],mode="log",vmax=10),(2,10))
        self.assertFalse(review([1,9],[4,4])["accepted"])
        self.assertTrue(review([1,9],[4,4])["collapsed"])
        self.assertFalse(review([1,9],[1,4],vmin=1)["accepted"])
        self.assertTrue(review([1,9],[1,9],mode="log")["accepted"])
    def test_constant_field_and_invalid_input(self):
        self.assertFalse(review([3,3],[3,3])["collapsed"])
        self.assertTrue(review([3,3],[3,3])["accepted"])
        for vals,kwargs in (([0,1],{"mode":"log"}),([1,float("nan")],{}),([],{}),([2,3],{"vmin":5})):
            with self.assertRaises(ValueError):expected_bounds(vals,**kwargs)
    def test_native_receipt(self):
        for tag,version in (("3108","3.10.8"),("3112","3.11.2")):
            raw=(Path(__file__).parent/f"streamplot-norm-{tag}-observed.json").read_bytes()
            self.assertEqual(hashlib.sha256(raw).hexdigest(),{"3108":"f54b59ef7b68580e6ea40185680240427bbd0c5bd18ff218dd68ce5287427733","3112":"ec53f6f75c977816ff55557a0d277174ca6ee980c39b8dd8a9ba28c2ac387fcb"}[tag])
            d=json.loads(raw)
            self.assertEqual(d["matplotlib"],version)
            self.assertEqual(len(d["cases"]),30)
            for route in ("unscaled","low-only","high-only"):
                self.assertEqual(d["summary"][route]["range_wrong"],6)
                self.assertEqual(d["summary"][route]["arrow_mismatch"],6)
            for route in ("explicit","prescaled"):
                self.assertEqual(d["summary"][route]["range_wrong"],0)
                self.assertEqual(d["summary"][route]["arrow_mismatch"],0)
            self.assertTrue(all(x["unique_arrow_colors"]==1 for x in d["cases"] if x["route"]=="unscaled"))
