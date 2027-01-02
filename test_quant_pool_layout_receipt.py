import unittest
from quant_pool_layout_receipt import expected,review
class Pool(unittest.TestCase):
    def test_layout(self):
        v=list(range(1,9))
        self.assertEqual(expected([1,2,2,2],v,"NHWC"),([1,1,1,2],[4,5]))
        self.assertEqual(expected([1,2,2,2],v,"NCHW"),([1,2,1,1],[2,6]))
    def test_tie(self):
        self.assertEqual(expected([1,2,1,2],[1,2,2,3],"NHWC"),([1,1,1,2],[2,2]))
    def test_shape(self):
        self.assertFalse(review([1,2,2,2],[5]*8,"NHWC",[1,2,1,1],[5,5])["matches"])
    def test_invalid(self):
        with self.assertRaises(ValueError):expected([1,2,2,2],[0]*7,"NHWC")
if __name__=="__main__":unittest.main()
