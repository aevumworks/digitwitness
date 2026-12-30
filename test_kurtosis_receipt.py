import unittest,io,struct,hashlib,itertools,math,tempfile,subprocess,sys,json
from pathlib import Path
from fractions import Fraction
from kurtosis_receipt import review,moments,exact_population_excess
class Tests(unittest.TestCase):
    def test_exact_integer_reference(self):
        for n in range(2,6):
            for vector in itertools.product((-2,0,3),repeat=n):
                if len(set(vector))==1:continue
                mean=Fraction(sum(vector),n)
                var=sum((v-mean)**2 for v in vector)/n
                expected=sum((v-mean)**4 for v in vector)/n/var**2-3
                b=struct.pack("<"+"q"*n,*vector);data=io.BytesIO(b)
                self.assertEqual(exact_population_excess(*moments(data)[:5]),expected)
    def test_invariance_and_readonly(self):
        values=[-(1<<63),-(1<<63)+1,-(1<<63)+2,-(1<<63)+3]
        raw=struct.pack("<4q",*values);pin=hashlib.sha256(raw).hexdigest()
        expected=float(Fraction(-34,25)).hex()
        self.assertTrue(review(io.BytesIO(raw),pin,expected)["matched"])
        for bad in ("inf","nan",float(-2.1).hex(),float(0).hex()):
            self.assertFalse(review(io.BytesIO(raw),pin,bad)["matched"])
        with self.assertRaises(ValueError):review(io.BytesIO(raw),"0"*64,expected)
    def test_partial_reads_and_cli(self):
        class Partial(io.BytesIO):
            def read(self,size):return super().read(min(size,7))
        raw=struct.pack("<4q",1,2,3,4);pin=hashlib.sha256(raw).hexdigest()
        expected=float(Fraction(-34,25)).hex()
        self.assertTrue(review(Partial(raw),pin,expected)["matched"])
        with tempfile.TemporaryDirectory() as d:
            f=Path(d)/"values.i64le";f.write_bytes(raw)
            script=Path(__file__).with_name("kurtosis_receipt.py")
            for observed,sha,code in ((expected,pin,0),("inf",pin,1),(expected,"0"*64,2)):
                result=subprocess.run([sys.executable,str(script),str(f),"--require-source-sha256",sha,"--observed-hex="+observed],capture_output=True,text=True)
                self.assertEqual(result.returncode,code,result.stderr)
                self.assertEqual(f.read_bytes(),raw)
                if code!=2:self.assertIs(json.loads(result.stdout)["matched"],code==0)

    def test_invalid_source(self):
        for raw in (b"",b"bad",struct.pack("<2q",3,3),struct.pack("<q",1)):
            with self.assertRaises(ValueError):review(io.BytesIO(raw),hashlib.sha256(raw).hexdigest(),float(0).hex())
if __name__=="__main__":unittest.main()
