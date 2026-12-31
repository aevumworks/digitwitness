import csv,io,json,hashlib
from pathlib import Path
import unittest
from csv_left_join_review import project,compare
from csv_left_join_trial import replay
class CSVLeftJoinTests(unittest.TestCase):
    def test_literal_projection(self):
        s=io.StringIO(newline="");w=csv.writer(s);w.writerow(["id","key","note"]);w.writerow(["甲","001","a\nb"]);w.writerow(["乙","1",""]);w.writerow(["丙","<NULL>",""])
        self.assertEqual(project(s.getvalue().encode("utf-8-sig"),["id","key"]),[["甲","001"],["乙","1"],["丙","<NULL>"]])
    def test_invalid_projection(self):
        for raw in (b"id,id\r\na,b\r\n",b"id,key\r\na,b,c\r\n",b'id,key\r\na,"b\r\n'):
            with self.assertRaises((ValueError,csv.Error)):project(raw,["id","key"])
        with self.assertRaises(ValueError):compare("a","b","c",left_pin=None,right_pin=None,left_id="x",right_id="y",keys=["key"],null_token="<NULL>",match_nulls=True)
    def test_offline_trial(self):
        raw=(Path(__file__).parent/"csv-left-join-trial-observed.json").read_bytes()
        self.assertEqual(hashlib.sha256(raw).hexdigest(),"7be5c309e981a89e9d06064a62314730b546aae8d526b5b09b50cb9f349567cf")
        d=json.loads(raw)
        self.assertEqual(replay(),d)
        self.assertEqual([row["exit"] for row in d["rows"]],[0,0,1,1,1,1,0,2,2])
        self.assertTrue(all(row["inputs_unchanged"] for row in d["rows"]))
    def test_actual_native_csv_captures(self):
        for tag,version,expected in (("223","2.2.3",[1,1,0]),("312","3.1.2",[0,0,0])):
            raw=(Path(__file__).parent/f"csv-left-join-{tag}-observed.json").read_bytes()
            self.assertEqual(hashlib.sha256(raw).hexdigest(),{"223":"0607a1991de98988395e787ed12214400dbf3e19037db3288a89f560c7219d35","312":"359ca99993c5bb96041effbc417249ef36d0260762d3f8ee45a3769a43668682"}[tag])
            d=json.loads(raw)
            self.assertEqual(d["pandas"],version)
            self.assertEqual([row["exit"] for row in d["rows"]],expected)
            self.assertTrue(all(row["inputs_unchanged"] for row in d["rows"]))
