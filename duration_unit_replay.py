"""Ordinary synthetic clip and measurement durations through real Pydantic JSON."""
from datetime import timedelta
import hashlib,json,subprocess,sys,tempfile
from pathlib import Path
import pandas as pd,pydantic
from pydantic import BaseModel,ConfigDict,TypeAdapter
from duration_unit_receipt import parse,review
ROOT=Path(__file__).resolve().parent
class Duration(timedelta):pass
VALUES=[0,1,-1,1001,-1001,500000,1000000,60000000,7200000000,-7200000000,86400000000,-86400000000]

def replay():
    records=[]
    with tempfile.TemporaryDirectory() as td:
        d=Path(td)
        for unit in ("seconds","milliseconds"):
            class Model(BaseModel):
                model_config=ConfigDict(ser_json_temporal=unit)
                duration:timedelta
            adapter=TypeAdapter(timedelta,config=ConfigDict(ser_json_temporal=unit))
            plan={"unit":unit,"rows":[{"id":str(i),"microseconds":v} for i,v in enumerate(VALUES)]}
            approval=d/"approval.json";approval.write_text(json.dumps(plan));pin=hashlib.sha256(approval.read_bytes()).hexdigest()
            for name,constructor in (("builtin",timedelta),("subclass",Duration),("pandas",pd.Timedelta)):
                objects=[constructor(microseconds=v) for v in VALUES]
                for route in ("adapter","model"):
                    delivered=[]
                    for i,value in enumerate(objects):
                        token=adapter.dump_json(value) if route=="adapter" else Model(duration=value).model_dump_json().encode()
                        parsed=json.loads(token)
                        number=parsed if route=="adapter" else parsed["duration"]
                        delivered.append({"id":str(i),"duration":number})
                    raw=json.dumps({"rows":delivered},allow_nan=False).encode()
                    p=d/"received.json";p.write_bytes(raw)
                    result=review(plan,parse(raw))
                    r=subprocess.run([sys.executable,"-B",str(ROOT/"duration_unit_receipt.py"),str(approval),str(p),"--require-approved-sha256",pin],capture_output=True,check=False)
                    assert r.returncode==(0 if result["matched"] else 1) and json.loads(r.stdout)==result
                    assert p.read_bytes()==raw and hashlib.sha256(approval.read_bytes()).hexdigest()==pin
                    records.append({"constructor":name,"route":route,"unit":unit,"different":result["different"],
                                    "matched":result["matched"],"observed_two_hours":delivered[8]["duration"]})
    return {"pydantic":pydantic.__version__,"pandas":pd.__version__,"values_per_case":len(VALUES),"cases":records,"inputs_unchanged":True}
if __name__=="__main__":print(json.dumps(replay(),sort_keys=True,indent=2))
