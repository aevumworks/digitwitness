"""Actual pandas grouped rolling covariance, preserved row and group identity."""
from fractions import Fraction
import hashlib
import itertools
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

import pandas as pd
import numpy as np
from grouped_covariance_receipt import review
from test_grouped_covariance_receipt import source,candidate

def replay():
    A=[("a0","A",2,5),("a1","A",6,9)];B=[("b0","B",1,10),("b1","B",3,2)]
    cases=[]
    with TemporaryDirectory() as d:
        p=Path(d)/"approved.csv";q=Path(d)/"observed.csv"
        for positions in itertools.combinations(range(4),2):
            a,b=iter(A),iter(B);rows=[next(a) if i in positions else next(b) for i in range(4)]
            raw=source(rows);pin=hashlib.sha256(raw).hexdigest();p.write_bytes(raw)
            frame=pd.DataFrame(rows,columns=["id","g","x","y"]).set_index("id")
            for sort in (True,False):
                series=frame.groupby("g",sort=sort)["x"].rolling(2).cov(frame["y"])
                observed=[((g,i),None if pd.isna(v) else Fraction(float(v))) for (g,i),v in series.items()]
                q.write_bytes(candidate(observed))
                result=review(raw,q.read_bytes(),pin,2,True)
                cmd=[sys.executable,"-S","-B","-m","grouped_covariance_receipt",str(p),str(q),"--require-source-sha256",pin,
                     "--window","2","--allow-null-cross-group"]
                r=subprocess.run(cmd,capture_output=True,timeout=15)
                assert r.returncode==int(not result["matched"]) and json.loads(r.stdout)==result
                # Numeric output and row ownership are checked together. All values are exact binary fractions in this fixture.
                control=[]
                for g,sub in frame.groupby("g",sort=sort):
                    for key,v in sub["x"].rolling(2).cov(sub["y"]).items():
                        control.append(((g,key),None if pd.isna(v) else Fraction(float(v))))
                q.write_bytes(candidate(control))
                assert review(raw,q.read_bytes(),pin,2)["matched"]
                assert subprocess.run(cmd[:-1],capture_output=True,timeout=15).returncode==0
                cases.append({"positions":positions,"sort":sort,"native_match":result["matched"],
                              "wrong_numeric_owner":result["cross_group_nonnull_rows"],
                              "wrong_approved_values":len(result["different_row_ordinals"]),
                              "null_placeholders":result["cross_group_null_placeholders"],"control_matches":True})
    return {"pandas":pd.__version__,"numpy":np.__version__,"native_cases":cases,
            "native_rejected":sum(not c["native_match"] for c in cases),
            "independent_group_controls":len(cases)}
if __name__=="__main__":print(json.dumps(replay(),sort_keys=True))
