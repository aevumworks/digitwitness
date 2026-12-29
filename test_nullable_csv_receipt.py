import csv
import io
import itertools
import unittest

from nullable_csv_receipt import decode, review


class NullableCSVReceiptTests(unittest.TestCase):
    def test_generated_oracle(self):
        values = [None, "", "0", "NA", "甲", 'a"b', "a,b", "a\r\nb", "\n", "\r"]
        expected = [list(row) for row in itertools.product(values, repeat=2)]
        stream = io.StringIO(newline="")
        csv.writer(stream, quoting=csv.QUOTE_NOTNULL).writerows(expected)
        raw = stream.getvalue()
        self.assertEqual(decode(raw, 2), expected)
        self.assertTrue(review(raw, expected, 2)["accepted"])
        # Ordinary readers lose this distinction even though row widths match.
        self.assertEqual(list(csv.reader(io.StringIO(raw, newline=""))),
                         [[v if v is not None else "" for v in row] for row in expected])

    def test_detects_null_empty_swaps(self):
        report = review('"",\r\n', [[None, ""]], 2)
        self.assertEqual(report["differing_cells"], [[1, 1], [1, 2]])
        self.assertFalse(report["accepted"])

    def test_missing_rows(self):
        self.assertFalse(review("", [[None, None]], 2)["accepted"])
        self.assertTrue(review(",\r\n", [[None, None]], 2)["accepted"])
        self.assertTrue(review("", [], 2)["accepted"])

    def test_invalid_dialect(self):
        for raw in ['a,"b"\r\n', '"a"xx,\r\n', '"a,\r\n', ',\n', ',', ',,\r\n', '\r\n', '"a",\r\n,']:
            with self.subTest(raw=raw), self.assertRaises(ValueError):
                decode(raw, 2)
        for width in [1, True, 0, 2.0]:
            with self.subTest(width=width), self.assertRaises(ValueError):
                decode("", width)

    def test_expected_types(self):
        for expected in [[[None, 0]], [[None]], {}, [[False, ""]]]:
            with self.subTest(expected=expected), self.assertRaises(ValueError):
                review("", expected, 2)


if __name__ == "__main__":
    unittest.main()
