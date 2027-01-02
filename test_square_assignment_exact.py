import copy,itertools,json,unittest
from pathlib import Path
from square_assignment_exact import center,certify,review
ROOT=Path(__file__).parent/"square-assignment-demo"
class ExactTests(unittest.TestCase):
    def setUp(self):
        self.p=json.loads((ROOT/"plan.json").read_text())
        self.cert=json.loads((ROOT/"certificate.json").read_text())
    def test_approved(self):self.assertTrue(review(self.p,self.cert)["accepted"])
    def test_offset_equivalence(self):
        c=center(self.p);a=self.p["costs"]
        for perm in itertools.permutations(range(len(a))):
            self.assertEqual(sum(a[i][j] for i,j in enumerate(perm)),c["offset"]+sum(c["costs"][i][j] for i,j in enumerate(perm)))
    def test_suboptimal(self):
        a=self.p["costs"];worst=max(itertools.permutations(range(len(a))),key=lambda p:sum(a[i][j] for i,j in enumerate(p)))
        with self.assertRaises(ValueError):certify(self.p,{r:self.p["columns"][j] for r,j in zip(self.p["rows"],worst)})
    def test_wrong_cost(self):
        self.cert["cost"]+=1;self.assertFalse(review(self.p,self.cert)["accepted"])
    def test_rectangular(self):
        self.p["columns"].pop()
        with self.assertRaises(ValueError):center(self.p)
    def test_range(self):
        p=dict(rows=["0","1"],columns=["0","1"],costs=[[0,2**60],[2**60,0]])
        with self.assertRaises(ValueError):center(p)
    def test_wrong_bijection(self):
        keys=list(self.cert["pairs"])
        self.cert["pairs"][keys[0]]=self.cert["pairs"][keys[1]]
        with self.assertRaises(ValueError):review(self.p,self.cert)
if __name__=="__main__":unittest.main()
