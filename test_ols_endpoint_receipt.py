import unittest
from fractions import Fraction
from ols_endpoint_receipt import exact_endpoint, review

class Endpoint(unittest.TestCase):
    def test_exact(self):
        self.assertEqual(exact_endpoint([[1,0],[0,1],[1,1]],[1,2,4]),[Fraction(4,3),Fraction(7,3)])
    def test_compare(self):
        x=[[1,0],[0,1],[1,1]]; y=[1,2,4]
        self.assertTrue(review(x,y,["1.333333333","2.333333333"])["matches"])
        self.assertEqual(review(x,y,["2.333333333","1.333333333"])["mismatches"][0]["column"],0)
    def test_bad(self):
        for x,y,c in [([[1,1],[2,2]],[1,2],[0,0]),([[True]],[1],[1]),([[1]],[1],[]),([[1]],[1],["NaN"])]:
            with self.subTest(x=x,y=y,c=c),self.assertRaises(ValueError):review(x,y,c)
    def test_permutation(self):
        self.assertEqual(exact_endpoint([[1,1],[1,0],[0,1]],[4,1,2]),[Fraction(4,3),Fraction(7,3)])
if __name__=="__main__":unittest.main()
