import hashlib,json,subprocess,sys,tempfile,unittest
from pathlib import Path
from ordered_cross_csv import approved,compare,table,export
ROOT=Path(__file__).resolve().parent
D=ROOT/'examples/cross-csv-demo'
PIN='c5ade657cac489d30c24d3e79c70217119daa375f8390fb653ab7b7816abea5e'
FILES={'plan.json':PIN,'native.csv':'b2370cbd50a2bc035c2b92423e5d52daa034e6054451466ec6f2d8509c206594','verified.csv':'b171861e8a07794334dcd269cc2ef367fd012c1edfc058c4dc621d65bc2e53fd','left.csv':'bcb9e906cb35876253cdc036616dd7c8ab066d9c402ff04479af8851aa8a0eac','right.csv':'5445a81515d2da699d144b630114fd71cfee1f126414e0facb5c8dbc10b7c801'}
def sha(raw):return hashlib.sha256(raw).hexdigest()
class CrossCSVTests(unittest.TestCase):
    def test_actual_native_files_and_verified_export(self):
        before={p.name:sha(p.read_bytes()) for p in D.iterdir()};self.assertEqual(before,FILES)
        p=json.loads((D/'plan.json').read_bytes());rows=approved(p,(D/'left.csv').read_bytes(),(D/'right.csv').read_bytes())
        self.assertEqual(list(rows),['001','02','中文','a,b']);self.assertEqual(rows['001'],{'lon':12,'lat':-6,'z':-3})
        self.assertEqual(compare(rows,table((D/'native.csv').read_bytes(),p['basis'],True))['changed_components'],12)
        self.assertTrue(compare(rows,table((D/'verified.csv').read_bytes(),p['basis'],True))['accepted'])
        self.assertTrue(compare(rows,table(export(rows,p['basis']),p['basis'],True))['accepted'])
        cmd=[sys.executable,'-S','-B',str(ROOT/'ordered_cross_csv.py'),str(D/'plan.json'),str(D/'left.csv'),str(D/'right.csv'),'--plan-sha256',PIN]
        for name,code in [('native.csv',1),('verified.csv',0)]:
            r=subprocess.run([*cmd,'--received',str(D/name)],capture_output=True,timeout=15);self.assertEqual(r.returncode,code)
            self.assertEqual(json.loads(r.stdout)['changed_records'],4 if code else 0)
        with tempfile.TemporaryDirectory(prefix='vector CSV 中文 ') as td:
            out=Path(td)/'exact.csv';cmdout=[*cmd,'--out',str(out)]
            r=subprocess.run(cmdout,capture_output=True,timeout=15);self.assertEqual(r.returncode,0,r.stderr)
            raw=out.read_bytes();self.assertEqual(sha(raw),json.loads(r.stdout)['output_sha256'])
            self.assertEqual(subprocess.run(cmdout,capture_output=True,timeout=15).returncode,2)
            self.assertEqual(out.read_bytes(),raw);self.assertEqual(list(Path(td).iterdir()),[out])
        self.assertEqual({p.name:sha(p.read_bytes()) for p in D.iterdir()},before)
    def test_reject_source_change_and_missing_roster(self):
        p=json.loads((D/'plan.json').read_bytes());a=(D/'left.csv').read_bytes();b=(D/'right.csv').read_bytes()
        with self.assertRaises(ValueError):approved(p,a+b'\n',b)
        smaller=b.splitlines(keepends=True)[0]+b.splitlines(keepends=True)[1];p['right_sha256']=sha(smaller)
        with self.assertRaises(ValueError):approved(p,a,smaller)
        for raw in (b'record,x,y\na,1,2\na,3,4\n',b'record,x,y\na,1,\n',b'record,x,x\na,1,2\n'):
            with self.assertRaises(ValueError):table(raw,['x','y','z'])
if __name__=='__main__':unittest.main()
