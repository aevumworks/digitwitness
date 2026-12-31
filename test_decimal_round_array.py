import unittest
from decimal import Decimal,localcontext
from decimal_round_array import unscaled,exact_decimal


class ExactCoefficientConversion(unittest.TestCase):
    def test_context_independent_exact_coefficients(self):
        cases=["0","1","-1","1234567890123456789012345678901234567890123456789012345678901234567890123456"]
        for prec in (1,3,28,110):
            with localcontext() as ctx:
                ctx.prec=prec
                for value in cases:
                    for scale in (0,1,36,74,76):
                        self.assertEqual(unscaled(exact_decimal(value,scale),scale),value)
                self.assertEqual(unscaled(Decimal("1.20"),3),"1200")
                self.assertEqual(unscaled(Decimal("-0.00"),2),"0")
                self.assertIsNone(unscaled(None,0))
    def test_no_truncation_or_unbounded_conversion(self):
        for value,scale in ((Decimal("1.234"),2),(Decimal("NaN"),2),(Decimal("1E1000"),0),(Decimal("1"),-1)):
            with self.assertRaises(ValueError):unscaled(value,scale)
        for value in ("01","-0","1.0","1"*77):
            with self.assertRaises(ValueError):exact_decimal(value,2)
