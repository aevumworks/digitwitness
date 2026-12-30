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

    def test_weekday_offset_matches_day_by_day_oracle(self):
        from datetime import date,timedelta
        from business_window_receipt import shift

        # All start weekdays and every offset in the supported range, in
        # both directions, including leap day and the year boundary.
        for base in (date(2020,2,24),date(2023,12,25)):
            for i in range(7):
                start=base+timedelta(days=i)
                self.assertEqual(shift(start,0),start)
                for sign in (-1,1):
                    current=start
                    for n in range(1,367):
                        current+=timedelta(days=sign)
                        while current.weekday()>=5:
                            current+=timedelta(days=sign)
                        self.assertEqual(shift(start,sign*n),current)

    def test_date_range_boundaries_preserve_overflow(self):
        from datetime import date
        from business_window_receipt import shift

        self.assertEqual(shift(date.min,0),date.min)
        self.assertEqual(shift(date.max,0),date.max)
        for bound,sign in ((date.min,-1),(date.max,1)):
            for n in (1,5,366):
                with self.assertRaises(OverflowError):
                    shift(bound,sign*n)

    def test_long_sparse_window_membership(self):
        from datetime import date,timedelta

        dates=[date(2020,1,1)+timedelta(days=i) for i in range(0,1500,3)]
        for sequence,sign in ((dates,1),(dates[::-1],-1)):
            for days in (1,5,366):
                for closed in ("left","right","both","neither"):
                    expected=[]
                    for i,current in enumerate(sequence):
                        far=current
                        for _ in range(days):
                            far-=timedelta(days=sign)
                            while far.weekday()>=5:
                                far-=timedelta(days=sign)
                        stop=i+int(closed in ("right","both"))
                        start=next((k for k,d in enumerate(sequence[:stop])
                            if sign*(d-far).days>0 or
                            (d==far and closed in ("left","both"))),stop)
                        expected.append((start,stop))
                    self.assertEqual(window_bounds([x.isoformat() for x in sequence],days,closed),expected)
