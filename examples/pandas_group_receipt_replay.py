"""Native pandas nullable groups and exact integer aggregation controls."""
import csv
import hashlib
import io
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import pandas as pd

ROOT=Path(__file__).resolve().parents[1]
NULL=r"\N"
SOURCE=[("A",9),("A",4),("B",None),("",3),(None,5),(None,None),("C",9223372036854775807),("C",1)]
def encode(header,data):
    out=io.StringIO(newline="")
    writer=csv.writer(out,lineterminator="\n");writer.writerow(header)
    writer.writerows([NULL if pd.isna(x) else x for x in row] for row in data)
    return out.getvalue().encode()

def trial():
    source=encode(["group","amount"],SOURCE)
    dataframe=pd.DataFrame({"group":pd.Series([x[0] for x in SOURCE],dtype="string"),
                           "amount":pd.Series([x[1] for x in SOURCE],dtype="Int64")})
    results={}
    with TemporaryDirectory() as tmp:
        root=Path(tmp);a=root/"source.csv";b=root/"summary.csv";a.write_bytes(source);pin=hashlib.sha256(source).hexdigest()
        for label,drop,minimum,exact,expected in (
            ("defaults",True,0,False,1),("include_missing_group",False,0,False,1),
            ("null_preserving",False,1,False,1),("exact_python_integer",False,1,True,0)):
            group=dataframe.groupby("group",dropna=drop)
            sizes=group.size();counts=group.amount.count()
            if exact:
                # Compute arbitrary precision in the caller rather than
                # converting a fixed-width pandas sum after overflow.
                data=[]
                for k,g in group:
                    values=[int(v) for v in g.amount if not pd.isna(v)]
                    data.append((k,len(g),len(values),sum(values) if values else None))
            else:
                sums=group.amount.sum(min_count=minimum)
                data=list(zip(sizes.index,sizes.tolist(),counts.tolist(),sums.tolist()))
            b.write_bytes(encode(["group","row_count","value_count","amount_sum"],data))
            r=subprocess.run([sys.executable,"-S","-B",str(ROOT/"grouped_integer_receipt.py"),str(a),str(b),"--require-source-sha256",pin],capture_output=True,timeout=30)
            assert r.returncode==expected,(label,r.stdout,r.stderr)
            check=json.loads(r.stdout)
            results[label]={"exit":r.returncode,"source_rows":check["source_rows"],"reported_rows":check["reported_rows"],
                "missing_groups":len(check["missing_group_ordinals"]),"different_groups":len(check["different_groups"]),
                "amount_c":next(int(row[3]) for row in data if row[0]=="C")}
    return {"pandas":pd.__version__,"cases":results}
if __name__=="__main__":print(json.dumps(trial(),sort_keys=True,indent=2))
