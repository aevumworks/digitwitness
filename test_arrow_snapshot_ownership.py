import unittest
from arrow_snapshot_ownership import assess
class OwnershipTest(unittest.TestCase):
    def test_alias_and_mutation(self):
        self.assertTrue(assess(False,True,False,False,True)["matches"])
        for flags in [(True,True,False,False,True),(False,False,False,False,True),
                      (False,True,True,False,True),(False,True,False,True,True),
                      (False,True,False,False,False)]:
            with self.subTest(flags=flags):self.assertFalse(assess(*flags)["matches"])
    def test_invalid_observation(self):
        with self.assertRaises(ValueError):assess(0,True,False,False,True)
