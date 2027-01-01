import hashlib
import json
from pathlib import Path
import unittest
from fixed_byte_roster import physical,review
HERE=Path(__file__).resolve().parent

class FixedByteTests(unittest.TestCase):
    def test_physical_width(self):
        self.assertEqual(physical(b"B\0C",4),b"B\0C\0")
        self.assertEqual(physical(b"",4),b"\0"*4)
        with self.assertRaises(ValueError):physical(b"abc",2)
        with self.assertRaises(ValueError):physical("abc",4)

    def test_actual(self):
        for tag in ("223","312"):
            a=json.loads((HERE/f"fixed-byte-{tag}-observed.json").read_bytes())
            for row in a["rows"]:
                self.assertTrue(review(row["plan"],row["declared_result"])["matched"])
                self.assertEqual(review(row["plan"],row["selected_result"])["matched"],row["mode"]=="constructor")

    def test_example(self):
        d=HERE/"examples/fixed-byte";raw=(d/"plan.json").read_bytes()
        self.assertEqual(hashlib.sha256(raw).hexdigest(),"d7a118b9303046bcf52543dfb12b8f3036af2c7d6cca952d346019125f42c5eb")
        p=json.loads(raw)
        self.assertFalse(review(p,json.loads((d/"selected.json").read_bytes()))["matched"])
        self.assertTrue(review(p,json.loads((d/"declared.json").read_bytes()))["matched"])

    def test_wrong_length_and_pairing(self):
        p={"width":2,"records":{"a":"6100","b":"6200"}}
        self.assertFalse(review(p,{"a":"6200","b":"6100"})["matched"])
        with self.assertRaises(ValueError):review({"width":2,"records":{"a":"61"}},{"a":"61"})
