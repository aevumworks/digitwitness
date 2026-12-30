import csv,hashlib,io,json,subprocess,sys,tempfile,unittest
from pathlib import Path
from calendar_step_receipt import review

def record(*rows):
    s=io.StringIO(newline='');w=csv.writer(s,lineterminator='\n');w.writerow(['id','start','end']);w.writerows(rows);return s.getvalue().encode()
def check(a,b):
    return review(a,b,hashlib.sha256(a).hexdigest())

class CalendarSteps(unittest.TestCase):
    def test_dual_endpoint_identity(self):
        a=record(('x','2025-03-09T00:00:00-05:00','2025-03-10T00:00:00-04:00'))
        same=record(('x','2025-03-09T05:00:00Z','2025-03-10T04:00:00Z'))
        self.assertTrue(check(a,same)['matched'])
        shifted=record(('x','2025-03-09T06:00:00Z','2025-03-10T05:00:00Z'))
        r=check(a,shifted);self.assertFalse(r['matched']);self.assertEqual((r['changed_start'],r['changed_end'],r['changed_elapsed_duration']),(1,1,0))
        fixed=record(('x','2025-03-09T05:00:00Z','2025-03-10T05:00:00Z'))
        self.assertEqual(check(a,fixed)['changed_elapsed_duration'],1)
        with self.assertRaises(ValueError):check(a,record(('x','2025-03-09T00:00:00','2025-03-10T00:00:00-04:00')))
        with self.assertRaises(ValueError):review(a,same,'0'*64)
    def test_all_captured_version_cases_and_cli(self):
        counts={}
        for file in ('calendar-step-223-observed.json','calendar-step-312-observed.json'):
            r=json.loads(Path(file).read_text());self.assertEqual(len(r['cases']),35)
            for row in r['cases']:
                actual=record((row['case'],row['start'],row['observed_end']))
                for field,status in [('calendar_end','calendar_match'),('fixed_end_utc','fixed_match')]:
                    a=record((row['case'],row['start'],row[field]));self.assertEqual(check(a,actual)['matched'],row[status])
            counts[r['pandas']]=sum(x['calendar_match'] for x in r['cases'] if x['method']=='Day')
        self.assertEqual(counts,{'2.2.3':1,'3.1.2':7})
        with tempfile.TemporaryDirectory(prefix='日期 review ') as td:
            p=Path(td);a=p/'approved.csv';b=p/'observed.csv';raw=record(('x','2025-03-09T00:00:00-05:00','2025-03-10T00:00:00-04:00'));a.write_bytes(raw);b.write_bytes(raw)
            args=[sys.executable,'-S','-B','calendar_step_receipt.py',str(a),str(b),'--require-approved-sha256',hashlib.sha256(raw).hexdigest()]
            self.assertEqual(subprocess.run(args,capture_output=True).returncode,0)
            b.write_bytes(record(('x','2025-03-09T00:00:00-05:00','2025-03-10T01:00:00-04:00')))
            self.assertEqual(subprocess.run(args,capture_output=True).returncode,1)
            self.assertEqual(subprocess.run(args[:-1]+['0'*64],capture_output=True).returncode,2)
if __name__=='__main__':unittest.main()
