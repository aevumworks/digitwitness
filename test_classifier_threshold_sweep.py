import unittest
import random
from classifier_threshold_receipt import expected_counts,review
from classifier_threshold_sweep import sweep


class SweepTests(unittest.TestCase):
    def test_random_oracle(self):
        rng=random.Random(513)
        for _ in range(200):
            n=rng.randrange(2,50)
            base=rng.choice([0,2**53,-2**53,2**60,-2**60])
            scores=[base+rng.randrange(-20,21) for _ in range(n)]
            labels=[0,1]+[rng.randrange(2) for _ in range(n-2)]
            plan={"scores":scores,"labels":labels}
            result=sweep(plan)
            cuts=["+inf"]+[str(x) for x in sorted(set(scores),reverse=True)]
            self.assertEqual(result["rows"],[{"threshold":x,**expected_counts(scores,labels,x)} for x in cuts])
            self.assertTrue(review(plan,result["rows"])["matched"])
            self.assertEqual((result["positives"],result["negatives"]),(sum(labels),len(labels)-sum(labels)))

    def test_extremes_ties_and_invalid(self):
        plan={"scores":[-2**63,2**63-1,2**63-1],"labels":[0,0,1]}
        r=sweep(plan)
        self.assertEqual(r["rows"],[{"threshold":"+inf","fp":0,"tp":0},
                                    {"threshold":str(2**63-1),"fp":1,"tp":1},
                                    {"threshold":str(-2**63),"fp":2,"tp":1}])
        for bad in ({"scores":[1,2],"labels":[0,0]},
                    {"scores":[1,2**63],"labels":[0,1]}):
            with self.assertRaises(ValueError):sweep(bad)


if __name__=="__main__":unittest.main()
