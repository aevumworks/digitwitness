import unittest
from numpy_comparison_order_receipt import expected

class ComparisonContractTest(unittest.TestCase):
    def test_different_semantics(self):
        self.assertEqual(expected("equal","int32",[True,False,True,False],[1,2,-2,0]),
                         {"binary":[True,False,False,True],"accumulate":[True,True,True,False]})
    def test_integer_precision(self):
        self.assertEqual(expected("greater","int64",[True,False],[2**63-1,-2**63])["binary"],[False,True])
    def test_refuse_unsupported(self):
        for args in [("equal","uint32",[True],[-1]),("equal","int8",[True],[128]),
                     ("equal","int8",[1],[1]),("equal","int8",[True],[True]),
                     ("equal","int8",[],[]),("equal","float32",[True],[1]),([], "int32",[True],[1])]:
            with self.subTest(args=args),self.assertRaises(ValueError):expected(*args)
