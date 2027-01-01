import copy
import hashlib
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from json_schema_roster import review

HERE=Path(__file__).resolve().parent
def digest(b):return hashlib.sha256(b).hexdigest()

class JsonSchemaTests(unittest.TestCase):
    def test_source_pinned_and_cli(self):
        with TemporaryDirectory(prefix="json source ") as tmp:
            root=Path(tmp)
            files={"甲.jsonl":b'{"id":1,"label":"first"}\n',"乙.jsonl":b'{"id":2,"label":"second","optional":true}\n'}
            for name,raw in files.items(): (root/name).write_bytes(raw)
            plan={"id_column":"id","files":{k:digest(v) for k,v in files.items()}}
            approved=root/"approved.json";approved.write_text(json.dumps(plan),encoding="utf-8")
            delivered=root/"observed.json"
            correct={"columns":["id","label","optional"],"rows":[{"id":1,"label":"first","optional":None},{"id":2,"label":"second","optional":True}]}
            omitted={"columns":["id","label"],"rows":[{"id":1,"label":"first"},{"id":2,"label":"second"}]}
            mismatch=copy.deepcopy(correct);mismatch["rows"][1]["optional"]=1
            wrongid=copy.deepcopy(correct);wrongid["rows"][1]["id"]=3
            for data,status in ((correct,0),(omitted,1),(mismatch,1),(wrongid,1)):
                delivered.write_text(json.dumps(data),encoding="utf-8")
                r=subprocess.run([sys.executable,"-S","-B",str(HERE/"json_schema_roster.py"),str(approved),str(root),str(delivered),"--plan-sha256",digest(approved.read_bytes())],capture_output=True,timeout=10)
                self.assertEqual(r.returncode,status,r.stderr)
                self.assertEqual(json.loads(r.stdout)["matched"],status==0)
                for name,raw in files.items(): self.assertEqual((root/name).read_bytes(),raw)
            self.assertEqual(review(plan,root,omitted)["missing_columns"],["optional"])
            self.assertEqual(review(plan,root,mismatch)["wrong_rows"],1)
            (root/"甲.jsonl").write_bytes(b'{"id":1}\n')
            with self.assertRaises(ValueError):review(plan,root,correct)
    def test_native_matrices(self):
        for v in ("156","201"):
            x=json.loads((HERE/f"json-sampling-{v}-observed.json").read_bytes())["cases"]
            self.assertEqual(len(x),24)
            for row in x:
                if row["mode"] in ("explicit","complete"):self.assertTrue(row["matching"])
                if row["status"]=="returned":self.assertEqual(row["matching"],row["receipt"]["matched"])
            if v=="156":
                self.assertEqual(sum(r["status"]!="returned" for r in x),7)
            else:
                bad=[r for r in x if not r["matching"]]
                self.assertEqual(len(bad),7)
                self.assertTrue(all(r["id_roster_matches"] and r["receipt"]["missing_columns"]==["extra"] for r in bad))
