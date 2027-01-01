import hashlib,json,unittest
from occurrence_receipt import review,instant
def dump(x):return json.dumps(x).encode()
def row(uid,rid,start,end):return {"uid":uid,"recurrence_id":rid,"start":start,"end":end}
class OccurrenceReceipt(unittest.TestCase):
    def test_offsets_compare_as_instants(self):
        a=[row("x","2026-03-08T09:00:00-04:00","2026-03-08T09:00:00-04:00","2026-03-08T10:00:00-04:00")]
        b=[row("x","2026-03-08T13:00:00Z","2026-03-08T13:00:00Z","2026-03-08T14:00:00Z")]
        r=review(dump(a),dump(b),hashlib.sha256(dump(a)).hexdigest())
        self.assertTrue(r["matches"])
    def test_moved_identity_not_current_start(self):
        a=[row("x","2026-03-07T14:00:00Z","2026-03-08T13:00:00Z","2026-03-08T14:00:00Z")]
        b=[dict(a[0],recurrence_id=a[0]["start"])]
        r=review(dump(a),dump(b),hashlib.sha256(dump(a)).hexdigest())
        self.assertFalse(r["matches"]);self.assertEqual(len(r["missing"]),1);self.assertEqual(len(r["extra"]),1)
    def test_duplicate_identity_unavailable(self):
        a=[row("x","2026-03-07T14:00:00Z","2026-03-08T13:00:00Z","2026-03-08T14:00:00Z")]
        with self.assertRaises(ValueError):review(dump(a),dump(a+a),hashlib.sha256(dump(a)).hexdigest())
        with self.assertRaises(ValueError):review(dump(a),dump(a),"0"*64)
    def test_refuse_floating_or_unknown(self):
        for v in ["2026-03-08T09:00:00","2026-03-08T09:00:00-00:00","2026-03-08"]:
            with self.assertRaises(ValueError):instant(v)
