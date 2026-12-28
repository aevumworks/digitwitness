import hashlib
import unittest
from grouped_membership_receipt import review
from test_grouped_integer_table import encode
class Membership(unittest.TestCase):
    def test_exact_members(self):
        head=["id","team","period","v"]
        source=encode([head,["001","a|b","c",1],["1","a","b|c",1],["NA","","NA",r"\N"]])
        pin=hashlib.sha256(source).hexdigest()
        def check(rows,**kw):return review(source,encode([head,*rows]),pin,"id",["team","period"],"v",**kw)
        exact=[["NA","","NA",r"\N"],["1","a","b|c",1],["001","a|b","c",1]]
        self.assertTrue(check(exact)["matched"])
        bad=[["001","a","b|c",1],["1","a|b","c",1],exact[0]]
        r=check(bad);self.assertFalse(r["matched"]);self.assertEqual(len(r["different_rows"]),2)
        self.assertEqual(check(exact[:2])["missing_row_ordinals"],[0])
        self.assertEqual(check(exact+[["x","a","b",1]])["unexpected_rows"],1)
        with self.assertRaises(ValueError):check(exact+[exact[0]])
        with self.assertRaises(ValueError):check(exact,expected_policy="0"*64)
    def test_large_equal_aggregates(self):
        header=["id","g","v"];rows=[[str(i),str(i%2),i//2] for i in range(10000)]
        source=encode([header,*rows]);pin=hashlib.sha256(source).hexdigest()
        bad=[header,*[[i,str(1-int(g)),v] for i,g,v in rows]]
        r=review(source,encode(bad),pin,"id",["g"],"v")
        self.assertEqual(len(r["different_rows"]),10000);self.assertEqual(r["source_rows"],r["observed_rows"])
