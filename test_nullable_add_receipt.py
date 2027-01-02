import json,unittest
from pathlib import Path
from nullable_add_receipt import expected,audit
class NullableAddTest(unittest.TestCase):
    def test_native_evidence(self):
        for tag in ("223","312"):
            rows=json.loads(Path(__file__).with_name(f"nullable-add-{tag}-observed.json").read_text())["observations"]
            self.assertEqual(len(rows),18)
            self.assertEqual(sum(bool(r["native_errors"]) for r in rows),12)
            self.assertEqual(sum(not e["value_matches"] for r in rows for e in r["native_errors"]),24)
            for r in rows:
                self.assertEqual(audit(r["left"],r["right"],r["native"],r["dtype"]),r["native_errors"])
                self.assertFalse(audit(r["left"],r["right"],r["control"],r["dtype"]))
    def test_value_and_kind(self):
        a={"r":{"x":2**53+1}};b={"s":{"x":None}}
        r=expected(a,b)
        got=[{**x,"dtype":"Int64"} for x in r]
        self.assertFalse(audit(a,b,got,"Int64"))
        got[0]["value"]="9007199254740992.0";got[0]["dtype"]="Float64"
        self.assertEqual(audit(a,b,got,"Int64"),[{"row":"r","column":"x","value_matches":False,"dtype_matches":False}])
        with self.assertRaises(ValueError):audit(a,b,got+[got[0]],"Int64")
