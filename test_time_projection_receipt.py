import unittest
from time_projection_receipt import review,parse
class ProjectionTests(unittest.TestCase):
    def test_same_instant_is_not_same_wall_or_offset(self):
        c={"schema":"digitwitness.time-projection.v1","source":"2027-03-14T18:15:00-06:00","policy":"instant"}
        o={"value":"2027-03-15T00:15Z"}
        r=review(c,o)
        self.assertTrue(r["match"]);self.assertFalse(r["wall_equal"]);self.assertFalse(r["offset_equal"])
        self.assertFalse(review({**c,"policy":"wall_offset"},o)["match"])
        self.assertTrue(review({**c,"policy":"wall_offset"},{"value":"2027-03-14T18:15-06:00"})["match"])
    def test_refuse_missing_unknown_and_bad_offset(self):
        for s in ["2027-03-14T18:15:00","2027-03-14T18:15:00-00:00","2027-03-14T18:15:00+01:99","2027-03-14T18:15:00+18:01","2027-02-30T18:15:00Z"]:
            with self.assertRaises(ValueError):parse(s)
        c={"schema":"digitwitness.time-projection.v1","source":"2027-03-14T18:15:00-06:00","policy":"zone_identity"}
        with self.assertRaises(ValueError):review(c,{"value":"2027-03-15T00:15Z"})
    def test_cli_pin_policy_and_malformed(self):
        import json,hashlib,tempfile,subprocess,sys
        from pathlib import Path
        with tempfile.TemporaryDirectory() as d:
            c=Path(d)/"approved.json";o=Path(d)/"observed.json"
            b=json.dumps({"schema":"digitwitness.time-projection.v1","source":"2027-03-14T18:15:00-06:00","policy":"instant"}).encode()
            c.write_bytes(b);o.write_text('{"value":"2027-03-15T00:15Z"}')
            pin=hashlib.sha256(b).hexdigest()
            def run(h):return subprocess.run([sys.executable,"-S","-B",str(Path(__file__).with_name("time_projection_receipt.py")),str(c),str(o),"--require-contract-sha256",h],capture_output=True)
            self.assertEqual(run(pin).returncode,0)
            self.assertEqual(run("0"*64).returncode,2)
            o.write_text('{"value":"2027-03-15T01:15Z"}')
            self.assertEqual(run(pin).returncode,1)
            o.write_text('{"value":"2027-03-15T00:15"}')
            self.assertEqual(run(pin).returncode,2)
