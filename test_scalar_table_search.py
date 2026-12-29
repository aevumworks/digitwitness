import unittest
from datetime import date
from decimal import Decimal
from uuid import UUID
from scalar_table_search import display_scalar,select,review
class ScalarSearchTests(unittest.TestCase):
    def test_safety_and_literal(self):
        class Loud:
            def __str__(self):raise RuntimeError("must not run")
        for value in (None,Decimal("NaN"),float("nan"),["secret"],{"x":1},Loud()):
            self.assertIsNone(display_scalar(value))
        self.assertEqual(display_scalar(date(2024,1,5)),"2024-01-05")
        self.assertEqual(display_scalar(Decimal("19.990")),"19.990")
        self.assertEqual(display_scalar(UUID(int=0)),"00000000-0000-0000-0000-000000000000")
        p={"query":"19.99","columns":["amount"],"rows":[{"id":"a","display":["19.990"]},{"id":"b","display":["19x99"]},{"id":"c","display":[None]}]}
        self.assertEqual(select(p),["a"]);self.assertFalse(review(p,["a","b"])["matched"])
    def test_casefold_and_no_null_text(self):
        p={"query":"STRASSE","columns":["text"],"rows":[{"id":"a","display":["Straße"]},{"id":"b","display":[None]}]}
        self.assertTrue(review(p,["a"])["matched"])
        self.assertEqual(select(dict(p,query="none")),[])
        p["rows"].append(p["rows"][0])
        with self.assertRaises(ValueError):select(p)
