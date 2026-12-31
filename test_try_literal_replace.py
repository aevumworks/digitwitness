import unittest
from try_literal_replace import run

class LiteralReplay(unittest.TestCase):
    def test_native_capture_verdicts(self):
        r=run()
        self.assertEqual(r["versions"],2)
        self.assertEqual(r["native_dataframes_this_run"],0)
        self.assertTrue(r["files_unchanged"])
        self.assertEqual([c["exit"] for c in r["cases"]],[0,1,1,0,2,0,0,1,2]*2)
        self.assertEqual([len(c["changed_ids"]) for c in r["cases"] if c["case"] in ("zero_insensitive","escaped_newline")],[9]*4)
if __name__=="__main__":unittest.main()
