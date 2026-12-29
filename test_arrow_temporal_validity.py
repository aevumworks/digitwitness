import unittest
from arrow_temporal_validity import needs_validity,MIN
class ValidityTest(unittest.TestCase):
    def test_collision(self):
        for mask in ([True,False,True,True],[False,True,True,True],[True,True,True,True]):
            self.assertTrue(needs_validity([MIN,MIN,MIN+1,7],mask))
        self.assertFalse(needs_validity([10,MIN,MIN+1,7],[True,False,True,True]))
    def test_reject(self):
        for w,v in [([0],[]),([True],[True]),([0],[1]),([2**63],[True]),([MIN-1],[False])]:
            with self.assertRaises(ValueError):needs_validity(w,v)
