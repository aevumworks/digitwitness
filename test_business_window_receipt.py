import unittest
from business_window_receipt import window_bounds

class BusinessWindowTest(unittest.TestCase):
    def test_descending_boundary(self):
        dates=["2020-01-08","2020-01-07","2020-01-06"]
        self.assertEqual(window_bounds(dates,1,"left"),[(0,0),(0,1),(1,2)])
        self.assertEqual(window_bounds(dates,1,"both"),[(0,1),(0,2),(1,3)])
        self.assertEqual(window_bounds(dates,1,"right"),[(0,1),(1,2),(2,3)])
        self.assertEqual(window_bounds(dates,1,"neither"),[(0,0),(1,1),(2,2)])

    def test_weekends_and_gaps(self):
        # Friday to Monday is one business day; Sat/Sun observations still
        # contribute when they lie in the approved interval.
        dates=["2020-01-10","2020-01-11","2020-01-12","2020-01-13"]
        self.assertEqual(window_bounds(dates,1,"both")[-1],(0,4))
        self.assertEqual(window_bounds(dates,1,"right")[-1],(1,4))
        self.assertEqual(window_bounds(dates[::-1],1,"both")[-1],(0,4))
        self.assertEqual(window_bounds(dates[::-1],1,"right")[-1],(1,4))

    def test_breaks_and_invalid(self):
        d=["2020-01-06","2020-01-08"]
        self.assertEqual(window_bounds(d,1,"both"),[(0,1),(1,2)])
        for values,n,closed in [([],1,"both"),([d[0],d[0]],1,"both"),
                                ([d[0],d[1],d[0]],1,"both"),
                                (["20200106"],1,"both"),(d,True,"both"),(d,0,"both"),
                                (d,367,"both"),(d,1,None),(d,1,[])]:
            with self.subTest(values=values,n=n,closed=closed),self.assertRaises(ValueError):
                window_bounds(values,n,closed)
