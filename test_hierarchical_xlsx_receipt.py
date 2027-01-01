import hashlib,importlib.util,json,subprocess,sys,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parent

class XlsxTests(unittest.TestCase):
    def test_fixed_native_summary(self):
        for version,pin in [('223','5c0a05a0e4eaf28ecd9d6291f8bb4898be86fa3357a2d55861a9dbaa7600536b'),('312','bf9613cd757f2972533655dd12520470039959997a9c1ef9cfdb3d5879b42c75')]:
            raw=(ROOT/f'hierarchical-xlsx-{version}-observed.json').read_bytes();self.assertEqual(hashlib.sha256(raw).hexdigest(),pin)
            rows=json.loads(raw)['counts'];self.assertEqual(rows['c']['wrong'],8);self.assertEqual(rows['c']['lost_nonempty_cells'],24)
            self.assertEqual(rows['padded-c']['match'],16);self.assertEqual(rows['python']['match'],16)

if __name__=='__main__':unittest.main()
