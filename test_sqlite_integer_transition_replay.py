import importlib.util
import json
from pathlib import Path
import shutil
import unittest

ROOT=Path(__file__).resolve().parent


@unittest.skipUnless(shutil.which("node"),"optional Node SQLite replay")
class TransitionReplayTest(unittest.TestCase):
    def test_actual_two_native_sqlite_builds(self):
        spec=importlib.util.spec_from_file_location("transition_replay",ROOT/"sqlite-integer-transition-replay.py")
        module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
        result=module.replay()
        frozen=json.loads((ROOT/"sqlite-integer-transition-observed.json").read_text())
        def versions(x):return x["python_sqlite"],x["rows"][0]["node"]["sqlite"]
        if versions(result)==versions(frozen):
            self.assertEqual(result,frozen)
        self.assertTrue(result["rows"][0]["node"]["all_steps_exact"])
        self.assertTrue(all(not r["node"]["all_steps_exact"] for r in result["rows"][1:]))


if __name__=="__main__":
    unittest.main()
