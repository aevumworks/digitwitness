import hashlib
import json
from pathlib import Path
import subprocess
import shutil
import sys
from tempfile import TemporaryDirectory
import unittest
import zipfile

from build_data_kit import build, FILES
from data_kit import COMMANDS

ROOT=Path(__file__).resolve().parent


class KitTests(unittest.TestCase):
    def test_actual_source_and_portable_receipts(self):
        with TemporaryDirectory(prefix="data kit ") as tmp:
            work=Path(tmp)
            kit=work/"data.pyz"
            kit.write_bytes(build())
            self.assertEqual(kit.read_bytes(),build())
            with zipfile.ZipFile(kit) as z:
                self.assertEqual(set(z.namelist()),set(FILES)|{"__main__.py"})
                self.assertIsNone(z.testzip())

            def invoke(prefix,args,isolated=True):
                return subprocess.run([sys.executable,*(["-I"] if isolated else []),"-S","-B",*prefix,*args],
                                      cwd=work,capture_output=True,timeout=20)

            def parity(command,args,status):
                original=invoke([str(ROOT/(COMMANDS[command]+".py"))],args,False)
                portable=invoke([str(kit),command],args)
                self.assertEqual(original.returncode,status,original.stderr)
                self.assertEqual(portable.returncode,status,portable.stderr)
                self.assertEqual(portable.stdout,original.stdout)
                return portable.stdout

            def write(name,value):
                path=work/name
                path.write_bytes(json.dumps(value).encode())
                return str(path)
            def digest(path):
                return hashlib.sha256(Path(path).read_bytes()).hexdigest()

            cases=[
                ("bins", {"values":[x.hex() for x in (-1e308,0.,1e308)],"bins":2},
                 [0,1,1],[1,0,1],"--require-plan-sha256"),
                ("duration", {"unit":"milliseconds","rows":[{"id":"clip","microseconds":7200000000}]},
                 {"rows":[{"id":"clip","duration":7200000.0}]},{"rows":[{"id":"clip","duration":7.2}]},"--require-approved-sha256"),
                ("decimal-round", {"precision":7,"scale":2,"ndigits":1,"mode":"half_to_even","coefficients":["125","135"]},
                 ["120","140"],["130","140"],"--plan-sha256"),
                ("ordered-table", {"key":"a","columns":[{"name":"a","kind":"string"},{"name":"b","kind":"int64"}],"rows":[["x",3],["y",8]]},
                 {"columns":[{"name":"a","kind":"string"},{"name":"b","kind":"int64"}],"rows":[["x",3],["y",8]]},
                 {"columns":[{"name":"a","kind":"string"},{"name":"b","kind":"int64"}],"rows":[["y",8],["x",3]]},"--plan-sha256"),
                ("fixed-byte", {"width":4,"records":{"甲":"42004300","乙":"41000000"}},
                 {"甲":"42004300","乙":"41000000"},{"甲":"41000000","乙":"42004300"},"--plan-sha256"),
            ]
            for command,plan,good,bad,flag in cases:
                a=write("批准.json",plan);pin=digest(a)
                for observed,status in ((good,0),(bad,1),(good,2)):
                    b=write("交付.json",observed)
                    args=[a]+(["--observed",b] if command=="bins" else [b])+[flag,pin if status!=2 else "0"*64]
                    before=(digest(a),digest(b))
                    parity(command,args,status)
                    self.assertEqual((digest(a),digest(b)),before)

            left=work/"left.csv";right=work/"right.csv";out=work/"pairs.csv"
            left.write_bytes(b"left_id,key\nL1,001\nL2,1\n")
            right.write_bytes(b"right_id,key\nR1,1\nR2,001\n")
            flags=["--left-sha256",digest(left),"--right-sha256",digest(right),
                   "--key","key","--null-token","<NULL>","--null-policy","never"]
            pair_args=[str(left),str(right),*flags]
            good=parity("csv-join-pairs",pair_args,0)
            out.write_bytes(good)
            review_args=[str(left),str(right),str(out),*flags]
            parity("csv-join-review",review_args,0)
            out.write_bytes(good.replace(b"R2",b"R1",1))
            parity("csv-join-review",review_args,1)
            badflags=[*flags];badflags[1]="0"*64
            parity("csv-join-pairs",[str(left),str(right),*badflags],2)
            parity("csv-join-review",[str(left),str(right),str(out),*badflags],2)
            multi=work/"多列头.csv"
            original=b"id,a,b\n,c,d\nx,001\ny,NA,003\n"
            multi.write_bytes(original)
            flags=[str(multi),"--header-depth","2","--source-sha256",digest(multi)]
            good={"columns":[["a","c"],["b","d"]],"rows":[{"id":"x","values":["001",None]},{"id":"y","values":["NA","003"]}]}
            observed=write("multi.json",good)
            parity("hierarchical-csv",[*flags,"--observed",observed],0)
            good["rows"][1]["values"][1]=None
            observed=write("multi.json",good)
            parity("hierarchical-csv",[*flags,"--observed",observed],1)
            self.assertEqual(parity("hierarchical-csv",[*flags,"--emit-padded"],0),b"id,a,b\r\n,c,d\r\nx,001,\r\ny,NA,003\r\n")
            invalid=flags[:-1]+["0"*64]
            self.assertEqual(parity("hierarchical-csv",[*invalid,"--emit-padded"],2),b"")
            self.assertEqual(multi.read_bytes(),original)
            self.assertEqual(invoke([str(kit),"not-bundled"],[]).returncode,2)
            self.assertIn(b"csv-join-review",invoke([str(kit),"--help"],[]).stdout)

    @unittest.skipUnless((ROOT/".git").exists() and shutil.which("git"), "Git checkout required")
    def test_actual_checkout_bytes(self):
        with TemporaryDirectory() as tmp:
            dest=Path(tmp)/"checkout";dest.mkdir()
            subprocess.run(["git","-c","core.autocrlf=true","checkout-index",
                            f"--prefix={dest.as_posix()}/",*FILES],
                           cwd=ROOT,check=True,capture_output=True)
            self.assertEqual(build(dest),build(ROOT))

    def test_builder_exclusive_output(self):
        with TemporaryDirectory() as tmp:
            out=Path(tmp)/"data.pyz"
            cmd=[sys.executable,"-I","-S",str(ROOT/"build_data_kit.py"),"--out",str(out)]
            self.assertEqual(subprocess.run(cmd,capture_output=True).returncode,0)
            before=out.read_bytes()
            self.assertEqual(subprocess.run(cmd,capture_output=True).returncode,2)
            self.assertEqual(out.read_bytes(),before)


if __name__=="__main__":
    unittest.main()
