"""Capture native pandas results and independently qualify with stdlib only."""
import json,hashlib,subprocess,tempfile,sys
from pathlib import Path
import pandas as pd
from grouped_boolean_diff_replay import token

def replay():
    cases=[]
    for dtype,vals in (("bool",[True,False,False,True]),("boolean",[True,None,False,True])):
        for lag in (-1,0,1):
            ids=[str(i) for i in range(4)];groups=["a","b","a","b"]
            rows=[{"id":i,"group":g,"value":v} for i,g,v in zip(ids,groups,vals)]
            approved=json.dumps({"rows":rows,"periods":lag},sort_keys=True).encode()
            pin=hashlib.sha256(approved).hexdigest()
            series=pd.Series(vals,dtype=dtype,index=ids);keys=pd.Series(groups,index=ids)
            for mode in ("native","xor_shift"):
                try:
                    if mode=="native":got=series.groupby(keys,sort=False).diff(lag)
                    else:
                        logical=series.astype("boolean")
                        got=logical ^ logical.groupby(keys,sort=False).shift(lag)
                    state="captured";data={str(k):token(v) for k,v in got.items()}
                except (TypeError,ValueError,NotImplementedError):
                    state="producer_error";data=None
                observed=json.dumps({"plan_sha256":pin,"values":data},sort_keys=True).encode()
                with tempfile.TemporaryDirectory() as d:
                    a,b=Path(d)/"approved.json",Path(d)/"observed.json"
                    a.write_bytes(approved);b.write_bytes(observed)
                    cmd=[sys.executable,"-S","-B","grouped_boolean_diff_receipt.py",str(a),str(b),"--require-plan-sha256",pin]
                    result=subprocess.run(cmd,capture_output=True)
                    stale=subprocess.run(cmd[:-1]+["0"*64],capture_output=True)
                    assert stale.returncode==2 and a.read_bytes()==approved and b.read_bytes()==observed
                    if mode=="xor_shift":assert result.returncode==0,result.stderr
                    if state=="producer_error":assert result.returncode==2
                    cases.append({"dtype":dtype,"periods":lag,"mode":mode,"source_state":state,
                                  "exit":result.returncode})
    return {"pandas":pd.__version__,"cases":cases,"stale_pin_refused":len(cases)}
if __name__=="__main__":print(json.dumps(replay(),sort_keys=True,indent=2))
