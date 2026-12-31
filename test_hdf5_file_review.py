import hashlib,json,tempfile,unittest
from pathlib import Path
from hdf5_file_review import review_files,snapshot

ROOT=Path(__file__).resolve().parent
PINS={
 "hdf5-file-315-observed.json":"3007756c0f2e190e8449296e919010219f79c252ad7a1d38a7e06fd1ce10ae04",
 "hdf5-file-316-observed.json":"43efba3a33a3d1cb32b95dc0386731c3e3aec45b9e80cb66ce490204f546ade9",
}

class FileReviewTests(unittest.TestCase):
    def test_pinned_actual_file_verdicts(self):
        for f,pin in PINS.items():
            raw=(ROOT/f).read_bytes();self.assertEqual(hashlib.sha256(raw).hexdigest(),pin)
            r=json.loads(raw)["outcomes"]
            self.assertEqual(set(r),{"mapped","native_unsigned","guard_wrong","read_wrong","missing_read","stale_approved_pin"})
            self.assertTrue(r["mapped"]["matched"])
            self.assertFalse(r["native_unsigned"]["read_matches"])
            self.assertEqual(r["native_unsigned"]["wrong_write_positions"],[1,5,8])
            self.assertEqual(r["guard_wrong"]["unselected_difference_positions"],[0])
            self.assertFalse(r["read_wrong"]["read_matches"]);self.assertTrue(r["read_wrong"]["after_matches"])
            self.assertEqual(r["missing_read"],{"exit":2})
            self.assertEqual(r["stale_approved_pin"],{"exit":2})
    def test_bounded_snapshot_is_read_only(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"源 文件.h5";data=b"fixture";p.write_bytes(data)
            self.assertEqual(snapshot(p),data)
            self.assertEqual(p.read_bytes(),data)
            with self.assertRaises(ValueError):snapshot(Path(d))
