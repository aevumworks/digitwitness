import math
import unittest
from logit_extent_receipt import logit_extent

class TestExtent(unittest.TestCase):
    def test_tail_and_endpoints(self):
        a=[0.,1e-100,.25,.9,1.,1.]
        v=logit_extent(iter(a))
        self.assertEqual((v.lower,v.upper),(1e-100,math.nextafter(1.,0.)))
        self.assertEqual((v.zeros,v.ones,v.interior),(1,2,3))
        self.assertEqual(a,[0.,1e-100,.25,.9,1.,1.])
    def test_exact_interior(self):
        x=logit_extent([.1,.9,.4]);self.assertEqual((x.lower,x.upper),(.1,.9))
    def test_rejects(self):
        for a in ([],[0,1],[.1,.1,1],[.1,.2,float('nan')],[.1,.2,-.1],[.1,.2,True],[.1,.2,10**1000],[.1,.2,'x']):
            with self.subTest(a=a),self.assertRaises(ValueError):logit_extent(a)
