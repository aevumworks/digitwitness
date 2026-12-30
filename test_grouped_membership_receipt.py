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

    def test_streaming_observed_order_and_complete_discrepancies(self):
        import random
        rng=random.Random(23)
        header=["id","a","b","v"]
        rows=[[str(i),str(i%5),str(i%7),i if i%3 else r"\N"] for i in range(40)]
        source=encode([header,*rows]);pin=hashlib.sha256(source).hexdigest()
        for case in range(64):
            candidate=[row.copy() for row in rows if rng.random()>.2]
            for row in candidate:
                if rng.random()<.25:row[1]="changed"
                if rng.random()<.25:row[2]="changed"
                if rng.random()<.25:row[3]=99
            candidate += [["x","new","new",1],["y","new","new",2]]
            rng.shuffle(candidate)
            obs={row[0]:row for row in candidate}
            expect_missing=[];expect_different=[]
            for ordinal,row in enumerate(rows):
                if row[0] not in obs:
                    expect_missing.append(ordinal);continue
                fields=[k for k,x,y in zip(header[1:],row[1:],obs[row[0]][1:]) if x!=y]
                if fields:expect_different.append({"source_row_ordinal":ordinal,"fields":fields})
            report=review(source,encode([header,*candidate]),pin,"id",["a","b"],"v")
            self.assertEqual(report["missing_row_ordinals"],expect_missing)
            self.assertEqual(report["different_rows"],expect_different)
            self.assertEqual(report["unexpected_rows"],2)
            self.assertEqual(report["observed_rows"],len(candidate))
        for duplicate in (rows[0],["x","new","new",1]):
            observed=encode([header,*rows,["x","new","new",1],duplicate])
            with self.assertRaises(ValueError):
                review(source,observed,pin,"id",["a","b"],"v")
