import unittest
from parquet_literal_projection import literal_ordinals

class LiteralOrdinals(unittest.TestCase):
    def test_literal_and_order(self):
        self.assertEqual(literal_ordinals(["a","a.b","é","e\u0301"],["a.b","e\u0301","a"]),[1,3,0])
    def test_invalid(self):
        for schema,req in [(["a","a"],["a"]),(["a"],[]),(["a"],["a","a"]),(["a"],["a.b"]),(["a"],"a"),("a",["a"]),(None,["a"]),(["a"],[1])]:
            with self.subTest(schema=schema,req=req),self.assertRaises(ValueError):
                literal_ordinals(schema,req)
