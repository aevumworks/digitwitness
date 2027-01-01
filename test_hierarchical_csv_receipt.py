import csv,hashlib,io,json,random,subprocess,sys,tempfile,unittest
from pathlib import Path
from hierarchical_csv_receipt import project,padded_csv,review
ROOT=Path(__file__).resolve().parent

class HierarchyTests(unittest.TestCase):
    def test_seeded_literal_oracle(self):
        rng=random.Random(73364)
        for _ in range(300):
            width=rng.randint(2,12);depth=rng.randint(1,4);n=rng.randint(1,8)
            cols=[[f'g{h}-{i}' for h in range(depth)] for i in range(width)]
            output=io.StringIO(newline='');writer=csv.writer(output,lineterminator='\r\n');rows=[]
            for h in range(depth):writer.writerow(['id' if h==0 else '',*[c[h] for c in cols]])
            for i in range(n):
                values=[rng.choice(['','001','NA','a,b','a\rb','a\nb','甲','"q"',' ']) for _ in range(rng.randrange(width+1))]
                id=f'row{i}';writer.writerow([id,*values]);rows.append({'id':id,'values':[v or None for v in values]+[None]*(width-len(values))})
            src=output.getvalue().encode('utf-8-sig');expected={'columns':cols,'rows':rows}
            self.assertEqual(project(src,depth),expected);self.assertEqual(project(padded_csv(src,depth),depth),expected)
            self.assertTrue(review(src,depth,expected)['accepted'])

    def test_actual_files_and_exit_codes(self):
        with tempfile.TemporaryDirectory(prefix='多层 CSV ') as temp:
            root=Path(temp);source=root/'original.csv';out=root/'delivery.json'
            raw=b'id,a,b\n,c,d\nx,001\ny,NA,003\nz,004,005\n';source.write_bytes(raw);pin=hashlib.sha256(raw).hexdigest()
            cmd=[sys.executable,'-S','-B',str(ROOT/'hierarchical_csv_receipt.py'),str(source),'--header-depth','2','--source-sha256',pin]
            expected={'columns':[['a','c'],['b','d']],'rows':[{'id':'x','values':['001',None]},{'id':'y','values':['NA','003']},{'id':'z','values':['004','005']}]}
            padded=subprocess.run([*cmd,'--emit-padded'],capture_output=True,timeout=15);self.assertEqual(padded.returncode,0);self.assertEqual(project(padded.stdout,2),expected)
            for altered,status in [(expected,0),({'columns':expected['columns'],'rows':expected['rows'][::-1]},1),({'columns':expected['columns'],'rows':[{'id':'x','values':['001',None]},{'id':'y','values':['NA',None]},expected['rows'][2]]},1),({'columns':expected['columns'],'rows':[{'id':'x','values':[1,None]}]},2)]:
                out.write_bytes(json.dumps(altered).encode());before=out.read_bytes()
                run=subprocess.run([*cmd,'--observed',str(out)],capture_output=True,timeout=15)
                self.assertEqual(run.returncode,status,run.stderr);self.assertEqual(out.read_bytes(),before);self.assertEqual(source.read_bytes(),raw)
                if status==1 and altered['rows'][0]['id']=='x':self.assertEqual(json.loads(run.stdout)['lost_nonempty_cells'],1)
            bad=cmd.copy();bad[-1]='0'*64;r=subprocess.run([*bad,'--emit-padded'],capture_output=True,timeout=15);self.assertEqual((r.returncode,r.stdout),(2,b''))

    def test_out_of_scope(self):
        for raw in [b'id,a,b\n,c\nx,1,2\n',b'id,a,a\n,c,c\nx,1,2\n',b'id,a,b\n,c,d\nx,1,2,3\n',b'id,a,b\n,c,d\nx,1\nx,2\n',b'id,a,b\n,c,d\n,1,2\n']:
            with self.assertRaises(ValueError):project(raw,2)
        with self.assertRaises(ValueError):project(b'id,a\nx,1',True)

if __name__=='__main__':unittest.main()
