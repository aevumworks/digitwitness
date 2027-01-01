import unittest
from hierarchy_cut_receipt import partition,review
class Cut(unittest.TestCase):
    def test_inversion(self):
        c=[[0,1],[2,3]];d=["1","0.577"]
        self.assertEqual(partition(3,c,d,"1"),[[0],[1],[2]])
        self.assertEqual(partition(3,c,d,"1.01"),[[0,1,2]])
        self.assertFalse(review(3,c,d,1,[0,0,1])["matches"])
    def test_independent_subtree(self):
        c=[[0,1],[2,3],[4,5]];d=[3,1,2]
        self.assertEqual(partition(4,c,d,2),[[0],[1],[2,3]])
        self.assertTrue(review(4,c,d,2,[99,32,-1,-1])["matches"])
    def test_same_count_wrong_members(self):
        self.assertFalse(review(4,[[0,1],[2,3],[4,5]],[1,1,4],2,[0,1,0,1])["matches"])
    def test_invalid(self):
        for c,d in [([[0,1],[0,3]],[1,2]),([[0,3],[1,2]],[1,2]),([[0,1],[2,3]],[1,"NaN"])]:
            with self.assertRaises(ValueError):partition(3,c,d,2)
        self.assertEqual(partition(1,[],[],0),[[0]])
if __name__=="__main__":unittest.main()
