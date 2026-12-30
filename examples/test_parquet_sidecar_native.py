import unittest,json,tempfile,subprocess,sys
from pathlib import Path
import pyarrow as pa
import pyarrow.parquet as pq
from parquet_sidecar_receipt import review,pin
def data(values,metadata=None):
    o=pa.BufferOutputStream();t=pa.table({"x":values})
    if metadata:t=t.replace_schema_metadata(metadata)
    pq.write_table(t,o,row_group_size=1);return o.getvalue().to_pybytes()
def sidecar(files,order=None,wrong_name=None):
    ms=[]
    for k in order or files:
        m=pq.read_metadata(pa.BufferReader(files[k]));m.set_file_path(wrong_name or k);ms.append(m)
    first=ms[0]
    for m in ms[1:]:first.append_row_groups(m)
    out=pa.BufferOutputStream();first.write_metadata_file(out);return out.getvalue().to_pybytes()
def check(files,side):
    plan=json.dumps({"files":[{"name":k,"sha256":pin(v)} for k,v in files.items()]}).encode()
    return review(plan,pin(plan),files,side)
class ReceiptTests(unittest.TestCase):
    def setUp(self):
        self.files={"a.parquet":data([1,2],{b"tag":b"first"}),"b.parquet":data([3,4],{b"tag":b"second"})}
    def test_good(self):
        self.assertTrue(check(self.files,sidecar(self.files))["matched"])
    def test_reordered_or_wrong_paths(self):
        r=check(self.files,sidecar(self.files,list(reversed(self.files))))
        self.assertFalse(r["matched"]);self.assertEqual(len(r["wrong_file_path_group_ordinals"]),4)
        r=check(self.files,sidecar(self.files,wrong_name="wrong.parquet"))
        self.assertFalse(r["matched"]);self.assertEqual(len(r["wrong_file_path_group_ordinals"]),4)
    def test_same_counts_wrong_data_metadata(self):
        wrong=dict(self.files);wrong["b.parquet"]=data([5,6],{b"tag":b"second"})
        r=check(self.files,sidecar(wrong));self.assertFalse(r["matched"]);self.assertTrue(r["row_group_count_matches"]);self.assertEqual(r["different_group_ordinals"],[2,3])
    def test_first_kv(self):
        wrong=dict(self.files);wrong["a.parquet"]=data([1,2],{b"tag":b"other"})
        r=check(self.files,sidecar(wrong));self.assertFalse(r["matched"]);self.assertFalse(r["first_key_values_match"])
    def test_cli(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            for k,v in self.files.items():(root/k).write_bytes(v)
            plan=json.dumps({"files":[{"name":k,"sha256":pin(v)} for k,v in self.files.items()]}).encode()
            p=root/"approved.json";p.write_bytes(plan);side=root/"_metadata"
            for value,code in ((sidecar(self.files),0),(sidecar(self.files,wrong_name="wrong.parquet"),1),(b"bad",2)):
                side.write_bytes(value)
                result=subprocess.run([sys.executable,str(Path(__file__).resolve().parents[1]/ "parquet_sidecar_receipt.py"),str(p),str(root),str(side),"--require-approved-sha256",pin(plan)],capture_output=True,text=True)
                self.assertEqual(result.returncode,code,result.stderr)
                self.assertEqual(side.read_bytes(),value)
                for k,v in self.files.items():self.assertEqual((root/k).read_bytes(),v)

    def test_approved_source_change(self):
        plan=json.dumps({"files":[{"name":k,"sha256":pin(v)} for k,v in self.files.items()]}).encode()
        wrong=dict(self.files);wrong["a.parquet"]=data([7,8])
        with self.assertRaises(ValueError):review(plan,pin(plan),wrong,sidecar(self.files))
if __name__=="__main__":unittest.main()
