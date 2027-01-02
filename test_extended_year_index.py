import datetime as dt
import random
import unittest
from extended_year_index import utc_microseconds, DAY


class CalendarTests(unittest.TestCase):
    def test_ordinary_datetime_independent_reference(self):
        rng=random.Random(1234)
        epoch=dt.datetime(1970,1,1,tzinfo=dt.timezone.utc)
        for _ in range(300):
            y=rng.randrange(2,9999);m=rng.randrange(1,13);d=rng.randrange(1,29)
            hour=rng.randrange(24);mi=rng.randrange(60);s=rng.randrange(60);us=rng.randrange(1000000)
            off=rng.randrange(-1439,1440)
            delta=dt.datetime(y,m,d,hour,mi,s,us,tzinfo=dt.timezone(dt.timedelta(minutes=off)))-epoch
            want=delta.days*DAY+delta.seconds*1000000+delta.microseconds
            self.assertEqual(utc_microseconds((y,m,d,hour,mi,s,us),off),want)

    def test_exact_400_year_cycle_across_zero(self):
        for y in (-10000,-400,-1,0,1,9600,10000):
            self.assertEqual(utc_microseconds((y+400,3,1,0,0,0,0),0)-utc_microseconds((y,3,1,0,0,0,0),0),146097*DAY)

    def test_invalid_dates_and_types(self):
        for row,off in [((10001,2,29,0,0,0,0),0),((0,2,30,0,0,0,0),0),
                        ((True,1,1,0,0,0,0),0),((0,1,1,0,0,60,0),0),
                        ((0,1,1,0,0,0,0),1440),((0,1,1,0,0,0,0),False)]:
            with self.assertRaises(ValueError):
                utc_microseconds(row,off)

if __name__=="__main__":
    unittest.main()
