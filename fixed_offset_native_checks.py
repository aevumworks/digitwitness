"""Required native tests, intentionally separate from no-dependency suite."""
import unittest
import pyarrow as pa
from fixed_offset_conversion import convert,iter_fixed_offset

class FixedOffsetNativeTests(unittest.TestCase):
    def test_native(self):
        from fixed_offset_native import correctness
        self.assertEqual(correctness(),{"checked_values":180})
    def test_bounds(self):
        a=pa.array([0,None,1],type=pa.timestamp("us",tz="+01:00"))
        self.assertEqual(list(iter_fixed_offset(a,1)),convert(a))
        self.assertEqual(convert(a.slice(0,0)),[])
        for wrong in (pa.array([1]),pa.array([0],type=pa.timestamp("ns",tz="+01:00")),pa.array([0],type=pa.timestamp("s",tz="UTC"))):
            with self.assertRaises(ValueError):convert(wrong)
        with self.assertRaises(ValueError):convert(a,0)
