import json
from pathlib import Path
import unittest
from parquet_nested_filter_replay import expected, ROWS


class NestedFilterTests(unittest.TestCase):
    def test_literal_dot_is_not_nested_path(self):
        self.assertEqual(expected(ROWS,[(("record","id"),"==",1)]),[0,4])
        self.assertEqual(expected(ROWS,[("record.id","==",1)]),[1,3,5])
        self.assertEqual(expected(ROWS,[(("record","id"),"!=",2)]),[0,4,5,7])
        self.assertEqual(expected(ROWS,[("group","==","b"),(("record","id"),"==",1)]),[4])
        self.assertEqual(expected(list(reversed(ROWS)),[(("record","id"),"==",1)]),[4,0])

    def test_native_matrix(self):
        for version,tag in (("24.0.0","240"),("25.0.1","2501")):
            d=json.loads(Path(__file__).with_name(f"parquet-nested-filter-{tag}-observed.json").read_bytes())
            self.assertEqual(d["pyarrow"],version)
            self.assertEqual(len(d["rows"]),144)
            self.assertEqual(d["summary"]["flat"],{"calls":48,"matches":12,"errors":36,"different":0})
            for route in ("nested","expression"):
                self.assertEqual(d["summary"][route],{"calls":48,"matches":48,"errors":0,"different":0})
            for r in d["rows"]:
                if r["route"]=="flat" and r["case"] in ("plain-first","literal-dot"):
                    self.assertEqual(r["status"],"match")
                if r["status"]=="match":self.assertEqual(r["observed"],r["expected"])


if __name__=="__main__":
    unittest.main()
