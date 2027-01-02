import hashlib,itertools,json,random,subprocess,sys,tempfile,unittest
from pathlib import Path
from square_assignment_csv import parse_matrix,solve_plan,records,csv_bytes,rows
ROOT=Path(__file__).parent/"square-csv-demo"
PIN="fb48af268fbfab7fe4754b2132db9901561a1f6ae10e38eda3db342d9df71b73"
KIT="113a4232efb4dcc70d982eea991d3b5c0f0d0eca66b112e42bcbfde084dce68d"
class CsvTests(unittest.TestCase):
    def test_exact_labels(self):
        p=parse_matrix((ROOT/"costs.csv").read_bytes())
        self.assertEqual(p["rows"],["001","任务二","comma,task","004"])
        c=solve_plan(p);self.assertEqual(c["cost"],4611686018427387963)
        self.assertEqual(rows(csv_bytes(records(p,c))),records(p,c))
    def test_invalid(self):
        for raw in (b"task,a,a\nr,1,2\ns,3,4\n",b"task,a\nr,1e3\n",b"task,a\nr,01\n",b"task,a,b\nr,1,2\n",b"task,a\nr,9223372036854775808\n"):
            with self.assertRaises(ValueError):parse_matrix(raw)
    def test_exhaustive(self):
        for seed in range(40):
            r=random.Random(seed);n=4
            costs=[[2**60+r.randrange(-50,51) for _ in range(n)] for _ in range(n)]
            p=parse_matrix(csv_bytes([["task","01","02","03","04"]]+[[str(i)]+list(map(str,c)) for i,c in enumerate(costs)]))
            c=solve_plan(p);self.assertEqual(c["cost"],min(sum(costs[i][j] for i,j in enumerate(perm)) for perm in itertools.permutations(range(n))))
    def test_portable(self):
        with tempfile.TemporaryDirectory() as folder:
            d=Path(folder)
            for name in ("costs.csv","assignment-csv.pyz"):(d/name).write_bytes((ROOT/name).read_bytes())
            self.assertEqual(hashlib.sha256((d/"assignment-csv.pyz").read_bytes()).hexdigest(),KIT)
            def run(action,*args,pin=PIN):
                r=subprocess.run([sys.executable,"-I","-S","assignment-csv.pyz",action,"costs.csv",*args,"--sha256",pin],cwd=d,capture_output=True)
                return r.returncode,json.loads(r.stdout)
            self.assertEqual(run("solve","cert.json")[0],0)
            self.assertEqual(run("export","cert.json","delivery.csv")[0],0)
            self.assertEqual(run("check","cert.json","delivery.csv")[1]["exact_cost"],"4611686018427387963")
            self.assertEqual(hashlib.sha256((d/"delivery.csv").read_bytes()).hexdigest(),"a4d71e46bcd134f2f6d9463204991d3b0be31c7be02e060e8a85afdd557a6660")
            self.assertEqual(run("solve","cert.json")[0],2)
            self.assertEqual(run("export","cert.json","delivery.csv")[0],2)
            self.assertEqual(run("solve","bad-pin.json",pin="0"*64)[0],2);self.assertFalse((d/"bad-pin.json").exists())
            wrong=rows((d/"delivery.csv").read_bytes());wrong[1][1]="not a worker";(d/"wrong.csv").write_bytes(csv_bytes(wrong))
            self.assertEqual(run("check","cert.json","wrong.csv")[0],1)
            wrong=rows((d/"delivery.csv").read_bytes());wrong[1][2]=str(int(wrong[1][2])+1);(d/"wrong-cost.csv").write_bytes(csv_bytes(wrong))
            self.assertEqual(run("check","cert.json","wrong-cost.csv")[0],1)
            c=json.loads((d/"cert.json").read_text());c["cost"]+=1;(d/"bad-cert.json").write_text(json.dumps(c))
            self.assertEqual(run("export","bad-cert.json","bad.csv")[0],2);self.assertFalse((d/"bad.csv").exists())
if __name__=="__main__":unittest.main()
