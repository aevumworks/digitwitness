import json,unittest
from pathlib import Path
from try_offset_admission import run
class OffsetTrial(unittest.TestCase):
    def test_digest_capture(self):
        result=run();self.assertEqual(result,json.loads(Path(__file__).with_name('try-offset-admission-observed.json').read_text(encoding='utf8')))
        self.assertEqual(result['outcomes']['normalized_invalid']['exit'],2)
        self.assertEqual(result['outcomes']['same_instant_wrong_source']['wrong_instant'],0)
        self.assertEqual(result['outcomes']['same_instant_wrong_source']['wrong_source'],2)
