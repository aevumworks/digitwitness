import unittest
from classifier_threshold_csv import verify


class CSVTests(unittest.TestCase):
    def test_roster(self):
        plan=b"score,label\n9007199254740992,0\n9007199254740993,1\n9007199254740993,0\n"
        result=b"threshold,fp,tp\n9007199254740993,1,1\n9007199254740992,2,1\n"
        self.assertTrue(verify(plan,result,False)["matched"])
        self.assertFalse(verify(plan,result,True)["matched"])
        self.assertTrue(verify(plan,result.replace(b"threshold,fp,tp\n",b"threshold,fp,tp\n+inf,0,0\n"),True)["matched"])
        self.assertFalse(verify(plan,result.splitlines()[0]+b"\n"+result.splitlines()[1]+b"\n",False)["matched"])
        self.assertFalse(verify(plan,b"\n".join([result.splitlines()[0],*reversed(result.splitlines()[1:])])+b"\n",False)["matched"])
        self.assertFalse(verify(plan,result.replace(b"9007199254740993",b"9007199254740992"),False)["matched"])
        with self.assertRaises(ValueError):verify(plan,result.replace(b"9007199254740993",b"9.007199254740993e15"),False)


if __name__=="__main__":unittest.main()
