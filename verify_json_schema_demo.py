"""Run the three captured outputs against independently pinned original JSONL files."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
ROOT=Path(__file__).resolve().parent
PLAN_PIN="3bd08b6e1f2c72c74332eaca64d03e7ebd1936ff5aa4f7c96e680fbac6fd3fbf"
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def run():
    plan=ROOT/"approved.json"
    base=[sys.executable,"-S","-B",str(ROOT/"json_schema_roster.py"),str(plan),str(ROOT/"source")]
    before={p:digest(p) for p in ROOT.rglob("*") if p.is_file()}
    for name,status in (("sampled",1),("full",0),("explicit",0)):
        command=[*base,str(ROOT/(name+".json")),"--plan-sha256",PLAN_PIN]
        result=subprocess.run(command,capture_output=True,timeout=15)
        if result.returncode!=status:raise ValueError("unexpected verifier verdict "+result.stderr.decode())
        report=json.loads(result.stdout)
        if report["expected_rows"]!=33 or report["delivered_rows"]!=33 or report["missing_columns"]!=(["extra"] if status else []) or report["missing_rows"] or report["extra_rows"] or report["wrong_rows"]:
            raise ValueError("unexpected receipt")
        print(name, "REJECT (missing extra)" if status else "PASS", "33/33 rows")
    if before!={p:digest(p) for p in ROOT.rglob("*") if p.is_file()}:
        raise ValueError("inputs changed")
    print("All three actual captures verified; original JSONL files unchanged.")
if __name__=="__main__":run()
