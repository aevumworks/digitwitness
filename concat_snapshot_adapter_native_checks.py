import unittest
try:import numpy as np
except ImportError:np=None
from concat_snapshot_adapter import concatenate_snapshot
@unittest.skipIf(np is None,"NumPy optional")
class SnapshotAdapterTest(unittest.TestCase):
    def test_overlap(self):
        a=np.arange(10,dtype=np.int64);out=a[1:9:2]
        returned=concatenate_snapshot([out[2:],out[:2]],out)
        self.assertIs(returned,out)
        self.assertEqual(a.tolist(),[0,5,2,7,4,1,6,3,8,9])
    def test_invalid_before_write(self):
        a=np.arange(4,dtype=np.int64);before=a.copy()
        with self.assertRaises(ValueError):concatenate_snapshot([a[:2]],a)
        with self.assertRaises(ValueError):concatenate_snapshot([a.astype(np.float64)],a)
        self.assertTrue(np.array_equal(a,before))
    def test_native_roster(self):
        from concat_snapshot_adapter_replay import replay
        r=replay()
        self.assertEqual(r["calls"],486)
        self.assertEqual((r["wrong"],r["guards_changed"],r["identity_wrong"]),(0,0,0))
    def test_benchmark_controls(self):
        from benchmark_concat_snapshot_adapter import run
        r=run(1000,2)
        self.assertEqual([x["scenario"] for x in r["rows"]],["disjoint","mixed","overlap"])
        for x in r["rows"]:
            self.assertEqual(set(x["results"]),{"all-copy","selective"})
            self.assertTrue(all(v["median_extra_traced_bytes"]>=0 for v in x["results"].values()))
