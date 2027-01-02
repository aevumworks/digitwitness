import unittest
from extended_year_parquet import contract,zone_name

class ParquetPlanTests(unittest.TestCase):
    def test_exact_roster_and_unit(self):
        plan={"offset_minutes":330,"rows":[{"id":"0001","fields":[1970,1,1,5,30,0,1]},{"id":"1","fields":[1970,1,1,5,30,0,2]}]}
        self.assertEqual(contract(plan),("+05:30",["0001","1"],[1,2]))
        self.assertEqual(zone_name(-480),"-08:00")
        self.assertEqual(zone_name(0),"UTC")

    def test_ambiguous_or_invalid_plan(self):
        base={"id":"x","fields":[0,2,29,0,0,0,0]}
        for rows in ([base,base],[],[dict(base,id=1)],[dict(base,fields=[1,2,29,0,0,0,0])]):
            with self.assertRaises(ValueError):
                contract({"offset_minutes":0,"rows":rows})

if __name__=="__main__":
    unittest.main()
