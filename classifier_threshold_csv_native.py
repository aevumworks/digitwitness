"""Actual sklearn confusion-matrix threshold files, independent CSV gate."""
import csv
import hashlib
import json
from pathlib import Path
import random
import subprocess
import sys
import tempfile
import numpy as np
import sklearn
from sklearn.metrics import confusion_matrix_at_thresholds


def replay():
    rng=random.Random(601)
    cases=[]
    with tempfile.TemporaryDirectory() as tmp:
        p=Path(tmp);source=p/"scores.csv";out=p/"thresholds.csv"
        for j in range(24):
            base=[0,2**53,-2**53,2**60,-2**60,2**63-128][j%6]
            scores=[base+rng.randrange(40) for _ in range(18)]
            labels=[0,1]+[rng.randrange(2) for _ in range(16)]
            with source.open("w",newline="") as f:
                w=csv.writer(f);w.writerow(["score","label"]);w.writerows(zip(scores,labels))
            tn,fp,fn,tp,cuts=confusion_matrix_at_thresholds(np.array(labels),np.array(scores,dtype=np.int64))
            rows=[(str(int(c)),int(f),int(t)) for c,f,t in zip(cuts,fp,tp)]
            pin=hashlib.sha256(source.read_bytes()).hexdigest()
            def write_and_check(values,code):
                with out.open("w",newline="") as f:
                    w=csv.writer(f);w.writerow(["threshold","fp","tp"]);w.writerows(values)
                r=subprocess.run([sys.executable,"-S","-B","classifier_threshold_csv.py",str(source),pin,str(out),"--roster","finite"],
                                 capture_output=True,text=True)
                if r.returncode!=code:raise ValueError(r.stderr+r.stdout)
                return json.loads(r.stdout)
            native=write_and_check(rows,0)
            missing=write_and_check(rows[1:],1)
            reordered=write_and_check(rows[::-1],1)
            wrong=rows[:];wrong[0]=(str(int(wrong[0][0])-1),wrong[0][1],wrong[0][2])
            changed=write_and_check(wrong,1)
            wrong=rows[:];wrong[0]=(wrong[0][0],wrong[0][1]+1,wrong[0][2])
            count=write_and_check(wrong,1)
            cases.append({"case":j,"rows":native["expected_count"],"native":native["matched"],
                          "missing_rejected":not missing["matched"],"reordered_rejected":not reordered["matched"],
                          "changed_threshold_rejected":not changed["matched"],"changed_count_rejected":not count["matched"]})
    return {"sklearn":sklearn.__version__,"cases":cases}


if __name__=="__main__":print(json.dumps(replay(),sort_keys=True))
