import unittest
from try_group_join import run
class GroupJoinTrial(unittest.TestCase):
    def test_captured_two_version_receipt(self):
        r=run();self.assertEqual(r["versions"],2)
        self.assertEqual([v["exit"] for v in r["cases"]],[1,0,0,1,2]*2)
        self.assertEqual([v["case"] for v in r["cases"]],["join","merge","reordered","missing","wrong_pin"]*2)
        self.assertTrue(r["files_unchanged"])
        self.assertEqual(r["native_dataframes_this_run"],0)
if __name__=="__main__":unittest.main()
