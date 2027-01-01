import hashlib,unittest
from pathlib import Path
from bar_error_label_svg import review_figure
ROOT=Path(__file__).resolve().parent
class FigureTests(unittest.TestCase):
    def test_pinned_rendered_figure(self):
        raw=(ROOT/'examples/bar-error-label-comparison.svg').read_bytes()
        self.assertEqual(hashlib.sha256(raw).hexdigest(),'8e9cb2e9920419b00d2985e070ea0d6e5f605f52998732a20d6d33d007322bd5')
        r=review_figure(raw);self.assertTrue(r['accepted']);self.assertEqual(r['label_pairs'],4)
        self.assertEqual(r['svg_y_deltas'],['0.000000','58.622087','-13.528174','0.000000'])
        bad=raw.replace(b'y="163.588518" transform="rotate(-0 495.230197 163.588518)"',b'y="162.588518" transform="rotate(-0 495.230197 162.588518)"')
        self.assertNotEqual(bad,raw);self.assertEqual(review_figure(bad)['different_positions'],[1])
if __name__=='__main__':unittest.main()
