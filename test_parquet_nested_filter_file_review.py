import hashlib
import json
import unittest

from parquet_nested_filter_file_review import compare_ids, load_plan


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


class PlanTests(unittest.TestCase):
    def test_order_and_duplicates(self):
        self.assertTrue(compare_ids([1,2],[1,2])["matched"])
        self.assertFalse(compare_ids([1,2],[2,1])["matched"])
        d=compare_ids([1,2],[1,1])
        self.assertEqual((d["missing_ids"],d["duplicate_observed_count"]),([2],1))

    def test_approved_shape(self):
        p={"source_sha256":"0"*64,"id_column":"rid","clauses":[{"field":["record","id"],"op":"==","value":1}],"expected_ids":[0,4]}
        raw=json.dumps(p).encode()
        self.assertEqual(load_plan(raw,sha(raw))[1],[(("record","id"),"==",1)])
        for bad in ({**p,"expected_ids":[0,0]},{**p,"clauses":[{"field":["record"],"op":"==","value":1}]},
                    {**p,"clauses":[{"field":"rid","op":"==","value":True}]}):
            b=json.dumps(bad).encode()
            with self.assertRaises(ValueError):load_plan(b,sha(b))
        with self.assertRaises(ValueError):load_plan(raw,"0"*64)


if __name__=="__main__":
    unittest.main()
