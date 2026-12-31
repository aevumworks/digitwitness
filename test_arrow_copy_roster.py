import unittest
from arrow_copy_readback import verify_roster


class NoReads:
    def __getattr__(self, name):
        raise AssertionError("invalid roster must not access filesystem")


class RosterPreflightTest(unittest.TestCase):
    def test_invalid_rosters_fail_before_reads(self):
        valid={"path":"example","size":1,"sha256":"a"*64}
        for entries in ([],[valid,valid],[valid,dict(valid,path="later",sha256="wrong")],
                        [dict(valid,size=True)],
                        [dict(valid,path=str(i),size=64*1024*1024) for i in range(3)]):
            with self.subTest(entries=entries),self.assertRaises(ValueError):
                verify_roster(NoReads(),entries)


if __name__=="__main__":
    unittest.main()
