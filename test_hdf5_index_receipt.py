import hashlib,json,subprocess,sys,tempfile,unittest
from pathlib import Path
from hdf5_index_receipt import expected,review,schedule
ROOT=Path(__file__).resolve().parent
PINS={
 "hdf5-index-315-observed.json":"30e862a6801b2a149bba957549b36f23efcc502ac06c600e00e6bf0d0deae202",
 "hdf5-index-316-observed.json":"9bc2c67e7a33ed05fea4607d30e203f5dbf301c0a9e5bf33f2cd0dced379a8b8",
}

def plan():
    return dict(source=[10,20,30,40],indices=[3,1],replacement=[-1,-2])

class HDF5IndexTests(unittest.TestCase):
    def test_schedule_and_original_order(self):
        p=plan();self.assertEqual(schedule(p),{"sorted_indices":[1,3],"sorted_replacement":[-2,-1],"restore_order":[1,0]})
        want=expected(p);self.assertEqual(want,{"read":[40,20],"after":[10,-2,30,-1]})
        self.assertTrue(review(p,want)["matched"])
        self.assertEqual(p["source"],[10,20,30,40])
        r=review(p,{"read":[20,40],"after":[0,-1,30,-2]})
        self.assertFalse(r["matched"]);self.assertFalse(r["read_matches"])
        self.assertEqual(r["unselected_difference_positions"],[0])
        self.assertEqual(r["wrong_write_positions"],[0,1,3])
    def test_invalid(self):
        for bad in ([1,1],[4,1],[-1,2],[True,2],[]):
            with self.subTest(bad=bad),self.assertRaises(ValueError):
                schedule(dict(plan(),indices=bad))
        self.assertFalse(review(plan(),{"read":[40,20],"after":[10,-2,30]})["size_matches"])
    def test_actual_pinned_observations(self):
        for f,pin in PINS.items():
            raw=(ROOT/f).read_bytes();self.assertEqual(hashlib.sha256(raw).hexdigest(),pin)
            r=json.loads(raw);c=r["counts"]
            self.assertEqual(sum(v["cases"] for v in c.values()),1000)
            self.assertEqual(sum(v["wrong_reads"] for v in c.values()),700)
            self.assertEqual(sum(v["wrong_writes"] for v in c.values()),700)
            self.assertEqual(c["i8"]["native_read_rejected"],175)
            self.assertEqual(c["i8"]["native_write_rejected"],175)
            self.assertTrue(all(v["adapter_wrong"]==v["guard_wrong"]==v["rejected_write_changed"]==0 for v in c.values()))
            for e in r["examples"]:
                self.assertEqual(expected(e["plan"]),e["expected"])
                self.assertFalse(review(e["plan"],{"read":e["read"],"after":e["after"]})["matched"])
    def test_cli_pin_and_unicode(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"批准 顺序.json";o=Path(d)/"实际 结果.json"
            raw=json.dumps(plan()).encode();p.write_bytes(raw)
            cmd=[sys.executable,"-S","-B",str(ROOT/"hdf5_index_receipt.py"),str(p),str(o),"--plan-sha256",hashlib.sha256(raw).hexdigest()]
            o.write_text(json.dumps(expected(plan())),encoding="utf8")
            self.assertEqual(subprocess.run(cmd,capture_output=True).returncode,0)
            o.write_text(json.dumps({"read":[],"after":[]}),encoding="utf8")
            self.assertEqual(subprocess.run(cmd,capture_output=True).returncode,1)
            p.write_bytes(raw+b" ")
            self.assertEqual(subprocess.run(cmd,capture_output=True).returncode,2)
