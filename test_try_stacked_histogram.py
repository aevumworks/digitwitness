import unittest
from try_stacked_histogram import run
class GeometryReplay(unittest.TestCase):
    def test_native_geometry_capture(self):
        r=run()
        self.assertEqual(r["native_plots_this_run"],0)
        self.assertTrue(r["files_unchanged"])
        self.assertEqual([x["exit"] for x in r["cases"]],[0,1,1,1,0,0,1,1,2]*2)
        self.assertEqual([x["wrong_patches"] for x in r["summary"]],[264,264])
        self.assertEqual([x["negative_extents"] for x in r["summary"]],[36,36])
if __name__=="__main__":unittest.main()
