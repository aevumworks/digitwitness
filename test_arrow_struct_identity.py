import unittest
from arrow_struct_identity import rows_from_columns,assess

class StructIdentityTest(unittest.TestCase):
    def test_names_and_nulls(self):
        names=["a\0b","a\0c"]
        ref=rows_from_columns(names,[[2**53+1,None],[2,3]],[True,False])
        self.assertEqual(ref,[{"a\0b":2**53+1,"a\0c":2},None])
        self.assertEqual(assess(ref,[{"a":2},None])["differences"],[{"row":0,"kind":"field_identity"}])
        self.assertEqual(assess(ref,[{"a\0b":float(2**53+1),"a\0c":2},None])["differences"],[{"row":0,"kind":"row_or_value"}])
        self.assertTrue(assess(ref,ref)["matches"])
    def test_type_only(self):
        self.assertEqual(assess([{"n":1}],[{"n":1.0}])["differences"],[{"row":0,"kind":"type_only"}])
    def test_invalid(self):
        for args in [(["a","a"],[[1],[2]],[True]),(["a"],[[1]],[1]),(["a"],[[True]],[True]),
                     (["a"],[[2**63]],[True]),(["a"],[[1,2]],[True]),(["a"],[[1]],[])]:
            with self.subTest(args=args),self.assertRaises(ValueError):rows_from_columns(*args)
