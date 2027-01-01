import csv,hashlib,importlib.util,io,json,random,subprocess,sys,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parent

class ExportTests(unittest.TestCase):
    def test_seeded_literal_workbook_roundtrips(self):
        from hierarchical_xlsx_export import encode
        from hierarchical_xlsx_receipt import observed_excel
        rng=random.Random(8182)
        for _ in range(72):
            n=rng.randint(1,6);depth=rng.randint(1,4);width=rng.randint(2,8)
            cols=[[f'h{h}-{i}' if h else 'group' for h in range(depth)] for i in range(width)]
            if depth==1:cols=[[f'h-{i}'] for i in range(width)]
            buf=io.StringIO(newline='');w=csv.writer(buf,lineterminator='\r\n')
            for h in range(depth):w.writerow(['id' if h==0 else '',*[c[h] for c in cols]])
            wanted=[]
            for i in range(n):
                values=[rng.choice(['001','NA','中文','a,b','a\rb','a\nb','="literal"','+12','-10','@name',' ','']) for _ in range(rng.randrange(width+1))]
                id=f'row{i}';w.writerow([id,*values]);wanted.append({'id':id,'values':[v or None for v in values]+[None]*(width-len(values))})
            raw,report=encode(buf.getvalue().encode('utf-8-sig'),depth)
            self.assertTrue(report['accepted']);self.assertEqual(observed_excel(raw,depth,width),{'columns':cols,'rows':wanted})

    def test_literal_carriage_returns_and_xml_text(self):
        from hierarchical_xlsx_export import encode
        from hierarchical_xlsx_receipt import observed_excel
        # The literal reference-looking text must remain literal text.
        names=['a\rb','a\nb','a\r\nb','&#13;','_x000D_','<t>',' x\r ']
        buf=io.StringIO(newline='');w=csv.writer(buf,lineterminator='\r\n')
        w.writerow(['id','field']);w.writerow(['','value'])
        for i,name in enumerate(names):w.writerow([f'r{i}',name])
        raw,receipt=encode(buf.getvalue().encode(),2)
        self.assertTrue(receipt['accepted'])
        self.assertEqual([row['values'][0] for row in observed_excel(raw,2,1)['rows']],names)

    def test_only_generated_sheet_text_changes(self):
        import openpyxl,zipfile
        from hierarchical_xlsx_export import restore_generated_text
        w=openpyxl.Workbook();w.active['A1']='line\rbreak';w.active['A2']='&#13;';buf=io.BytesIO();w.save(buf);w.close()
        original=buf.getvalue();fixed=restore_generated_text(original,{"A1":"line\rbreak"})
        member='xl/worksheets/sheet1.xml'
        with zipfile.ZipFile(io.BytesIO(original)) as old,zipfile.ZipFile(io.BytesIO(fixed)) as new:
            self.assertEqual(old.namelist(),new.namelist())
            for name in old.namelist():
                if name!=member:self.assertEqual(old.read(name),new.read(name))
            self.assertIn(b'line&#13;break',new.read(member))
            self.assertIn(b'&amp;#13;',new.read(member))
        decoded=openpyxl.load_workbook(io.BytesIO(fixed));self.assertEqual(decoded.active['A1'].value,'line\rbreak');self.assertEqual(decoded.active['A2'].value,'&#13;');decoded.close()
        if openpyxl.LXML:self.assertEqual(original,fixed)
        else:self.assertNotEqual(original,fixed)

    def test_translated_text_stream(self):
        import openpyxl,zipfile
        from hierarchical_xlsx_export import restore_generated_text
        values={'A1':'a\rb','A2':'a\nb','A3':'a\r\nb','A4':'a\r & < > \nb'}
        w=openpyxl.Workbook()
        for cell in values:w.active[cell]='FIXTURE_'+cell
        buf=io.BytesIO();w.save(buf);w.close()
        # Simulate the stdlib writer's Windows text-stream representation,
        # even when this test is executing on Linux or with lxml enabled.
        target=io.BytesIO();member='xl/worksheets/sheet1.xml'
        with zipfile.ZipFile(buf) as old,zipfile.ZipFile(target,'w') as new:
            for entry in old.infolist():
                raw=old.read(entry)
                if entry.filename==member:
                    # Use newline-free placeholders to avoid translating
                    # an already translated Windows writer output twice.
                    fragments={'A1':b'a\rb','A2':b'a\r\nb',
                               'A3':b'a\r\r\nb','A4':b'a\r &amp; &lt; &gt; \r\nb'}
                    for coordinate,fragment in fragments.items():
                        marker=('FIXTURE_'+coordinate).encode('ascii')
                        self.assertEqual(raw.count(marker),1)
                        raw=raw.replace(marker,fragment)
                new.writestr(entry,raw)
        corrected=restore_generated_text(target.getvalue(),values)
        workbook=openpyxl.load_workbook(io.BytesIO(corrected))
        self.assertEqual({c:workbook.active[c].value for c in values},values);workbook.close()
        with self.assertRaises(ValueError):restore_generated_text(target.getvalue(),{'A1':'wrong\rtext'})
        with self.assertRaises(ValueError):restore_generated_text(target.getvalue(),{'B1':'missing\ntext'})

    def test_pinned_real_workbooks(self):
        from hierarchical_xlsx_receipt import check
        from hierarchical_xlsx_export import encode
        folder=ROOT/'examples'/'hierarchical-xlsx';source=(folder/'approved.csv').read_bytes()
        self.assertEqual(hashlib.sha256(source).hexdigest(),'ee6c043c5ec312e931a9f4953497c1ba20c10f4a629a4d67dec2ebf56d8a7f7d')
        for name,loss,pin in [('native-c.xlsx',2,'17f9ad6f31cfdfe7725c4b315ec3d0fc1d2ba67461de8b53ea65132cc8134228'),('verified.xlsx',0,'99febd5aab4ece7453de82f60fc91c12c5abde9d4ff72315d63e68d4f0d679e6')]:
            raw=(folder/name).read_bytes();self.assertEqual(hashlib.sha256(raw).hexdigest(),pin)
            r=check(source,2,raw);self.assertEqual(r['lost_nonempty_cells'],loss);self.assertEqual(r['accepted'],loss==0)
        self.assertTrue(encode(source,2)[1]['accepted'])

    def test_explicit_new_file_and_literal_formula_text(self):
        import openpyxl
        with tempfile.TemporaryDirectory(prefix='多层 Excel export ') as td:
            d=Path(td);source=d/'approved.csv';out=d/'delivery.xlsx';raw=b'id,a,b\n,c,d\nx,001\ny,NA,=1+1\nz,004,005\n';source.write_bytes(raw);pin=hashlib.sha256(raw).hexdigest()
            cmd=[sys.executable,'-B',str(ROOT/'hierarchical_xlsx_export.py'),str(source),'--header-depth','2','--source-sha256',pin,'--out',str(out)]
            r=subprocess.run(cmd,capture_output=True,timeout=15);self.assertEqual(r.returncode,0,r.stderr);before=out.read_bytes()
            wb=openpyxl.load_workbook(out,data_only=False);self.assertEqual((wb.active['C5'].value,wb.active['C5'].data_type),('=1+1','s'));wb.close()
            self.assertEqual(json.loads(r.stdout)['workbook_sha256'],hashlib.sha256(before).hexdigest())
            self.assertEqual(subprocess.run(cmd,capture_output=True,timeout=15).returncode,2)
            for field,value in [('--out',str(source)),('--source-sha256','0'*64)]:
                bad=cmd.copy();bad[bad.index(field)+1]=value;self.assertEqual(subprocess.run(bad,capture_output=True,timeout=15).returncode,2)
            self.assertEqual((source.read_bytes(),out.read_bytes()),(raw,before));self.assertEqual(set(d.iterdir()),{source,out})

if __name__=='__main__':unittest.main()
