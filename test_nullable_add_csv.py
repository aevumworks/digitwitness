from pathlib import Path
import json,tempfile,unittest,subprocess,sys
from nullable_add_csv import prepare,publish,sha,parse
D=Path(__file__).with_name("nullable-add-csv-demo")
PINS={'nullable-add-csv.pyz': '489d68e8c8fd93b6694c2c005871623c2a8592053aa2f3fc049cd95e014ab32f', 'delivered.csv': '429ff058f9f2933f4500ec4cb49e40d2f986693f5c72ce7337595df6e4b723ef', 'approved.json': '2228c817aa9b6fd11b5326275492b3e7578143cb7055138ece64b90577d5414b', 'right.csv': '72df9152cd3da544a72bee7995c55ec0305d197b41c1fec077e5ee68b9dbab80', 'left.csv': 'ea686508e2a8c4e2cc2f19f2a414199cf81a90f393b3562d4672dd16334c0d68'}
class CSVTest(unittest.TestCase):
    def test_pinned_delivery(self):
        for name,digest in PINS.items():self.assertEqual(sha((D/name).read_bytes()),digest)
        p=D/"approved.json";left=D/"left.csv";right=D/"right.csv"
        raw=p.read_bytes();self.assertEqual(prepare(left,right,p,sha(raw)),(D/"delivered.csv").read_bytes())
        cols,rows=parse((D/"delivered.csv").read_bytes(),"id","Int64")
        self.assertEqual(cols,["balance","credit","shared"])
        self.assertEqual(rows["001"]["balance"],9007199254740993)
        self.assertEqual(rows["002"]["credit"],9007199254740995)
        self.assertEqual(rows["key,3"]["balance"],1152921504606846979)
        self.assertIsNone(rows["004"]["credit"]);self.assertEqual(rows["004"]["balance"],0)
    def test_invalid_and_overflow(self):
        for raw in (b"id,x\na,01\n",b"id,x\na,1\na,2\n",b"id,x,x\na,1,2\n",b"id,x\na,1,2\n"):
            with self.assertRaises(ValueError):parse(raw,"id","Int64")
        with tempfile.TemporaryDirectory() as tmp:
            d=Path(tmp);a=d/"a.csv";b=d/"b.csv";p=d/"p.json"
            a.write_bytes(b"id,x\na,18446744073709551615\n");b.write_bytes(b"id,x\na,1\n")
            spec=dict(version=1,key="id",dtype="UInt64",left_sha256=sha(a.read_bytes()),right_sha256=sha(b.read_bytes()))
            raw=json.dumps(spec).encode();p.write_bytes(raw)
            with self.assertRaises(OverflowError):prepare(a,b,p,sha(raw))
            b.write_bytes(b"id,x\na,0\n")
            with self.assertRaises(ValueError):prepare(a,b,p,sha(raw))
            spec["right_sha256"]=sha(b.read_bytes());raw=json.dumps(spec).encode();p.write_bytes(raw)
            self.assertEqual(prepare(a,b,p,sha(raw)),a.read_bytes())
    def test_portable(self):
        from build_nullable_add_csv import build
        with tempfile.TemporaryDirectory() as tmp:
            d=Path(tmp);kit=d/"portable.pyz";target=d/"actual.csv"
            build(kit);self.assertEqual(kit.read_bytes(),(D/"nullable-add-csv.pyz").read_bytes())
            args=[sys.executable,"-S","-B",str(kit),*[str(D/name) for name in ("left.csv","right.csv","approved.json")],str(target),"--sha256",PINS["approved.json"]]
            self.assertEqual(subprocess.run(args,cwd=d,capture_output=True).returncode,0)
            self.assertEqual(target.read_bytes(),(D/"delivered.csv").read_bytes())
    def test_cli_and_existing_output(self):
        with tempfile.TemporaryDirectory() as tmp:
            target=Path(tmp)/"out.csv";script=Path(__file__).with_name("nullable_add_csv.py")
            args=[sys.executable,"-S","-B",str(script),*[str(D/name) for name in ("left.csv","right.csv","approved.json")],str(target),"--sha256",sha((D/"approved.json").read_bytes())]
            self.assertEqual(subprocess.run(args,capture_output=True).returncode,0)
            self.assertEqual(target.read_bytes(),(D/"delivered.csv").read_bytes())
            before=target.read_bytes();self.assertEqual(subprocess.run(args,capture_output=True).returncode,2)
            self.assertEqual(target.read_bytes(),before)
            self.assertEqual(list(Path(tmp).iterdir()),[target])
