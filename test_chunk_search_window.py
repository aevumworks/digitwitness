import hashlib,json,unittest
from pathlib import Path
from chunk_search_receipt import review
ROOT=Path(__file__).resolve().parent
class WindowEvidenceTests(unittest.TestCase):
    def test_pinned_window_control(self):
        raw=(ROOT/"chunk-search-window-2700-observed.json").read_bytes()
        self.assertEqual(hashlib.sha256(raw).hexdigest(),"8d465f9a7572398eb68d82ab9181125243b8269df558e1d8d19bbf15fd698266")
        d=json.loads(raw);counts=d["counts"]
        self.assertEqual(sum(r["calls"] for r in counts.values()),8736)
        self.assertEqual(sum(r["needles"] for r in counts.values()),58240)
        self.assertEqual(sum(r["native_wrong"] for r in counts.values()),1248)
        self.assertEqual(sum(r["wrong_native_positions"] for r in counts.values()),1872)
        self.assertTrue(all(r["trimmed_wrong"]==r["valid_window_wrong"]==r["new_buffer_calls"]==0 for r in counts.values()))
        for e in d["examples"]:
            self.assertFalse(review(e["plan"],e["native"])["matched"])
            self.assertTrue(review(e["plan"],e["trimmed"])["matched"])
            self.assertTrue(e["same_buffer_refs"])
