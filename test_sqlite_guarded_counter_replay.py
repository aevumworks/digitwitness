import importlib.util
from pathlib import Path
import unittest

spec=importlib.util.spec_from_file_location("guarded",Path(__file__).with_name("sqlite-guarded-counter-replay.py"))
module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)


class GuardedCounterTest(unittest.TestCase):
    def test_actual_guarded_boundary_matrix(self):
        report=module.matrix()
        self.assertEqual([report[k] for k in ("cases","accepted","rejected","other_controls")],
                         [162,122,40,11])

    def test_actual_writer_contention_then_bound_check(self):
        result=module.contention()
        self.assertEqual(len(result),4)
        self.assertTrue(all(r["first_returned"]==1 and r["second_while_locked"]=="SQLITE_BUSY"
                            and r["second_after_commit"]==0 for r in result))


if __name__=="__main__":
    unittest.main()
