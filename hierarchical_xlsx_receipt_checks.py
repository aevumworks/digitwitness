import hashlib,json,subprocess,sys,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parent

class WorkbookFileTests(unittest.TestCase):
    def test_actual_workbook_file(self):
        import openpyxl
        with tempfile.TemporaryDirectory(prefix='多层 Excel ') as td:
            root=Path(td);source=root/'approved.csv';dest=root/'received.xlsx';raw=b'id,a,b\n,c,d\nx,001\ny,NA,003\nz,004,005\n';source.write_bytes(raw);pin=hashlib.sha256(raw).hexdigest()
            cmd=[sys.executable,'-B',str(ROOT/'hierarchical_xlsx_receipt.py'),str(source),str(dest),'--header-depth','2','--source-sha256']
            for variant,status in [('good',0),('lost',1),('formula',2),('number',2),('wrongpin',2)]:
                wb=openpyxl.Workbook();ws=wb.active
                for row in [('id','a','b'),(None,'c','d'),(None,None,None),('x','001',None),('y','NA','003'),('z','004','005')]:ws.append(row)
                if variant=='lost':ws['C5']=None
                if variant=='formula':ws['B4']='=1+1'
                if variant=='number':ws['B4']=1
                wb.save(dest);before=dest.read_bytes()
                r=subprocess.run([*cmd,'0'*64 if variant=='wrongpin' else pin],capture_output=True,timeout=15)
                self.assertEqual(r.returncode,status,r.stderr);self.assertEqual((source.read_bytes(),dest.read_bytes()),(raw,before))
                if status==1:self.assertEqual(json.loads(r.stdout)['lost_nonempty_cells'],1)

if __name__=='__main__':unittest.main()
