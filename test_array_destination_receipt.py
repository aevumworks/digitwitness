"""No-site-package roster validation, with real NumPy checks in native CI."""
import unittest
from array_destination_receipt import review
class DestinationRosterTests(unittest.TestCase):
    def test_missing_even_without_numpy(self):
        plan=[{"id":k,"shape":[4],"dtype":"<i8","sha256":"0"*64} for k in ("a","b")]
        r=review(plan,[])
        self.assertFalse(r["match"])
        self.assertEqual(r["missing_ids"],["a","b"])
    def test_ambiguous_or_invalid_plan(self):
        record={"id":"a","shape":[4],"dtype":"<i8","sha256":"0"*64}
        for plan in ([],[record,record],[{**record,"sha256":"invalid"}],[{**record,"shape":[-1]}]):
            with self.assertRaises(ValueError):review(plan,[])
