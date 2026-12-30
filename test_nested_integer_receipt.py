import hashlib,json,unittest
from nested_integer_receipt import review

def data(rows,container="list",size=None,value_type="int64"):
    return json.dumps(dict(container=container,size=size,value_type=value_type,rows=rows),sort_keys=True).encode()
def check(a,b):return review(a,b,hashlib.sha256(a).hexdigest())

class NestedIntegerTests(unittest.TestCase):
    def test_same_schema_rounding(self):
        a=data([None,[],[None],["9007199254740993",None]])
        b=data([None,[],[None],["9007199254740992",None]])
        r=check(a,b)
        self.assertTrue(r["schema_matches"]);self.assertTrue(r["null_topology_matches"])
        self.assertFalse(r["matched"]);self.assertEqual(r["different_rows"],1)
        self.assertTrue(check(a,a)["matched"])

    def test_float_exact_value_is_not_integer_schema(self):
        a=data([["7",None]])
        b=data([[float(7).hex(),None]],value_type="float64")
        r=check(a,b)
        self.assertTrue(r["numeric_rows_match"]);self.assertFalse(r["matched"])
        a=data([["9007199254740993"]])
        b=data([[float(9007199254740993).hex()]],value_type="float64")
        self.assertFalse(check(a,b)["numeric_rows_match"])

    def test_outer_and_inner_null_distinct(self):
        a=data([None,[],[None]])
        for b in (data([[],None,[None]]),data([None,[],[]]),data([None,[]])):
            self.assertFalse(check(a,b)["null_topology_matches"])

    def test_unsigned_and_fixed_width(self):
        a=data([["18446744073709551615",None]],"fixed_size_list",2,"uint64")
        self.assertTrue(check(a,a)["matched"])
        b=data([["18446744073709551615",None]],value_type="uint64")
        self.assertFalse(check(a,b)["schema_matches"])
        for bad in (data([["18446744073709551616",None]],"fixed_size_list",2,"uint64"),
                    data([["1"]],"fixed_size_list",2,"uint64"),
                    data([["-1",None]],"fixed_size_list",2,"uint64")):
            with self.assertRaises(ValueError):check(a,bad)

    def test_pin(self):
        a=data([["1"]])
        with self.assertRaises(ValueError):review(a,a,"0"*64)
