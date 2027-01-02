import json,unittest
from pathlib import Path
from nullable_add_receipt import audit
class ExactAdditionEvidence(unittest.TestCase):
    def test_native_adapter(self):
        for tag in ("223","312"):
            source=json.loads(Path(__file__).with_name(f"nullable-add-{tag}-observed.json").read_text())["observations"]
            data=json.loads(Path(__file__).with_name(f"nullable-add-exact-{tag}-observed.json").read_text())
            rows=data["observations"]
            self.assertEqual(data["stress"]["cells"],100000)
            self.assertGreater(data["stress"]["native_value_errors"],0)
            self.assertEqual(data["stress"]["exact_value_errors"],0)
            self.assertEqual(len(rows),27)
            for r,p in zip(rows[:18],source):
                self.assertTrue(r["accepted"] and r["source_unchanged"])
                self.assertFalse(audit(p["left"],p["right"],r["cells"],r["dtype"]))
            for r in rows[18:24]:
                correct=int(r["left"])+int(r["right"])
                low,high=(-(1<<63),(1<<63)-1) if r["dtype"]=="Int64" else (0,(1<<64)-1)
                self.assertEqual(r["accepted"],low<=correct<=high)
                if r["accepted"]:self.assertEqual(int(r["exact"]),correct)
                else:self.assertNotEqual(int(r["native"]),correct)
            self.assertEqual([r["case"] for r in rows[24:]],["float","duplicate","unsigned"])
            self.assertFalse(any(r["accepted"] for r in rows[24:]))
