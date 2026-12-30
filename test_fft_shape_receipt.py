import unittest
from fft_shape_receipt import expected_shape,require_shape
class FFTShapeTest(unittest.TestCase):
    def test_shapes(self):
        self.assertEqual(expected_shape((1,3),"fft",[-1]),(1,3))
        self.assertEqual(expected_shape((1,3),"rfft",[-1]),(1,2))
        self.assertEqual(expected_shape((2,3,1),"irfftn",[0,1]),(2,4,1))
        self.assertEqual(expected_shape((2,3,1),"rfftn",[1,0],[4,6]),(4,4,1))
        self.assertEqual(expected_shape((4,1),"hfft",[0]),(6,1))
    def test_reject(self):
        for shape,kind,axes,n,out in (((1,3),"fft",[-1],None,(4,3)),((1,3),"fft",[-1],None,(1,4)),((1,3),"fft",[1],None,(1,3,1)),((1,3),"fft",[1],None,(True,3)),((1,3),"fft",[1],[0],(1,3)),((1,3),"fftn",[1,-1],None,(1,3))):
            with self.assertRaises(ValueError):require_shape(shape,kind,axes,n,out)
