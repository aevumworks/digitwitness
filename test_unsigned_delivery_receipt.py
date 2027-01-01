import unittest
from unsigned_delivery_receipt import review
class Unsigned(unittest.TestCase):
    def test_unsigned(self):
        raw=[-1,0,-128]
        self.assertTrue(review("int8",raw,"true",{"dtype":"int8","marker":"true","raw":raw,"decoded":[255,0,128]})["matches"])
    def test_lost_marker(self):
        raw=[-1,0,-128]
        self.assertEqual(review("int8",raw,"true",{"dtype":"int8","marker":None,"raw":raw,"decoded":raw})["issues"],["sign_declaration","decoded_values"])
    def test_signed(self):
        raw=[65535,32768,0]
        self.assertTrue(review("uint16",raw,"false",{"dtype":"uint16","marker":"false","raw":raw,"decoded":[-1,-32768,0]})["matches"])
    def test_invalid(self):
        for dtype,raw,m in [("float32",[0],None),("int8",[128],"true"),("uint8",[True],"true"),("uint8",[0],"yes")]:
            with self.assertRaises(ValueError):review(dtype,raw,m,{})
if __name__=="__main__":unittest.main()
