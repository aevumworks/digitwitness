import hashlib,json,random,sys,subprocess
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from raw_mask_delivery_receipt import review
sha=lambda x:hashlib.sha256(x).hexdigest()
class RawSelectionTest(unittest.TestCase):
    def test_many_rows_and_wrong_selection(self):
        with TemporaryDirectory() as d:
            root=Path(d);src=root/"src";out=root/"out";src.mkdir();out.mkdir()
            n=70001
            mask=bytes(i%3==0 for i in range(n));(src/"mask").write_bytes(mask)
            columns=[]
            for name,w in [("a",4),("b",8)]:
                data=b"".join(i.to_bytes(w,"little") for i in range(n))
                (src/name).write_bytes(data)
                (out/name).write_bytes(b"".join(data[i*w:(i+1)*w] for i in range(n) if mask[i]))
                columns.append({"source":name,"received":name,"width":w,"sha256":sha(data)})
            plan={"rows":n,"mask":{"path":"mask","sha256":sha(mask)},"columns":columns}
            self.assertTrue(review(plan,src,out)["matched"])
            got=(out/"a").read_bytes()
            (out/"a").write_bytes(got[4:8]+got[:4]+got[8:])
            r=review(plan,src,out);self.assertFalse(r["matched"]);self.assertEqual(r["columns"][0]["first_difference_row"],0)
            (out/"a").write_bytes(got[:-1]);self.assertEqual(review(plan,src,out)["columns"][0]["status"],"differs")
            (out/"a").unlink();self.assertEqual(review(plan,src,out)["columns"][0]["status"],"missing")
            (src/"mask").write_bytes(bytes([1-mask[0]])+mask[1:])
            with self.assertRaises(ValueError):review(plan,src,out)
    def test_empty_and_cli_pin(self):
        with TemporaryDirectory() as d:
            root=Path(d);src=root/"src";out=root/"out";src.mkdir();out.mkdir()
            for p in [src/"mask",src/"a",out/"a"]:p.write_bytes(b"")
            plan={"rows":0,"mask":{"path":"mask","sha256":sha(b"")},"columns":[{"source":"a","received":"a","width":8,"sha256":sha(b"")}]}
            p=root/"plan.json";p.write_text(json.dumps(plan));pin=sha(p.read_bytes())
            cmd=[sys.executable,"-S","-B",str(Path(__file__).with_name("raw_mask_delivery_receipt.py")),str(p),str(src),str(out),"--require-plan-sha256"]
            self.assertEqual(subprocess.run(cmd+[pin],capture_output=True).returncode,0)
            (out/"a").write_bytes(b"x")
            self.assertEqual(subprocess.run(cmd+[pin],capture_output=True).returncode,1)
            self.assertEqual(subprocess.run(cmd+["0"*64],capture_output=True).returncode,2)
    def test_native_pinned_outputs(self):
        root=Path(__file__).resolve().parent
        for tag,pin in [("235","13803ae9de4afc1fbb8e2db348ea4b1e125ba2830b29cb4596f3b347dbaffdd6"),
                        ("260","5a170ecdf57bd0d8c9e131941b7c64e4c1c6fade36c7a03bb0140ce996b7c1e6")]:
            raw=(root/f"raw-mask-delivery-{tag}-observed.json").read_bytes()
            self.assertEqual(sha(raw),pin)
            data=json.loads(raw)
            self.assertTrue(data["good"]["matched"])
            self.assertEqual([x["status"] for x in data["bad"]["columns"]],["differs"]*3)
            self.assertEqual([x["selected_rows"] for x in data["good"]["columns"]],[499357]*3)
