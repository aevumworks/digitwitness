import unittest
from duration_unit_receipt import parse,review

class DurationReceipt(unittest.TestCase):
    def test_explicit_unit(self):
        p=parse('{"unit":"milliseconds","rows":[{"id":"clip","microseconds":7200000000}]}')
        self.assertTrue(review(p,parse('{"rows":[{"id":"clip","duration":7200000.0}]}'))["matched"])
        self.assertEqual(review(p,parse('{"rows":[{"id":"clip","duration":7.2}]}'))["different"],["clip"])
    def test_roster_order_and_numbers(self):
        a=parse('{"unit":"seconds","rows":[{"id":"a","microseconds":1},{"id":"b","microseconds":-1001}]}')
        self.assertTrue(review(a,parse('{"rows":[{"id":"a","duration":1e-6},{"id":"b","duration":-0.001001}]}'))["matched"])
        self.assertFalse(review(a,parse('{"rows":[{"id":"b","duration":-0.001001},{"id":"a","duration":1e-6}]}'))["matched"])
        self.assertFalse(review(a,parse('{"rows":[{"id":"a","duration":1e-6}]}'))["matched"])
        with self.assertRaises(ValueError):review(a,parse('{"rows":[{"id":"a","duration":"1e-6"}]}'))
    def test_duplicate_nonfinite_rejection(self):
        for x in ('{"a":1,"a":2}','{"a":Infinity}','{"a":NaN}'):
            with self.assertRaises(ValueError):parse(x)
