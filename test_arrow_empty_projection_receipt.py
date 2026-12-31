import unittest
from arrow_empty_projection_receipt import review, MAX_ROWS


class Receipt(unittest.TestCase):
    def test_zero_width_is_not_zero_rows(self):
        self.assertTrue(review(3, 3, 0)["matched"])
        self.assertFalse(review(3, 0, 0)["matched"])
        self.assertTrue(review(0, 0, 0)["matched"])

    def test_right_row_count_wrong_projection(self):
        self.assertFalse(review(3, 3, 1)["matched"])

    def test_exact_integer_counts(self):
        for bad in (-1, True, 1.0, "1", MAX_ROWS + 1):
            for args in ((bad, 0, 0), (0, bad, 0), (0, 0, bad)):
                with self.subTest(args=args), self.assertRaises(ValueError):
                    review(*args)
        self.assertTrue(review(MAX_ROWS, MAX_ROWS, 0)["matched"])
