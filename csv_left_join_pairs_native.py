"""Compare synthetic approved CSV pair generation with actual pandas merge."""
import csv
import hashlib
import io
import itertools
import json
from pathlib import Path
import tempfile

import pandas as pd
from csv_left_join_pairs import produce
from csv_left_join_review import compare


def experiment():
    null="<NULL>"
    values=[null,"","001","1","海,风","north\nsouth"]
    left=[(f"l{i}",a,b) for i,(a,b) in enumerate(itertools.product(values,[null,"q"]))]
    right=[(f"r{i}",a,b) for i,(a,b) in enumerate(itertools.product(values[::2],[null,"q"]))]
    right.append(("dup",right[0][1],right[0][2]))
    result=[]
    with tempfile.TemporaryDirectory() as tmp:
        a=Path(tmp)/"left.csv";b=Path(tmp)/"right.csv";o=Path(tmp)/"out.csv"
        def write(path,ident,rows):
            with path.open("w",encoding="utf8",newline="") as f:
                w=csv.writer(f);w.writerow([ident,"k","n"]);w.writerows(rows)
            return hashlib.sha256(path.read_bytes()).hexdigest()
        def df(rows,ident,dtype):
            return pd.DataFrame([(i,None if k==null else k,None if n==null else n) for i,k,n in rows],
                                columns=[ident,"k","n"]).astype({"k":dtype,"n":dtype})
        for reverse,dtype,match,inner in itertools.product((False,True),("object","string"),(False,True),(False,True)):
            l=left[::-1] if reverse else left;r=right[::-1] if reverse else right
            lp=write(a,"left_id",l);rp=write(b,"right_id",r)
            opts=dict(left_pin=lp,right_pin=rp,left_id="left_id",right_id="right_id",keys=["k","n"],
                      null_token=null,match_nulls=match,inner=inner)
            raw=produce(a,b,**opts);o.write_bytes(raw)
            if not compare(a,b,o,**opts)["accepted"]:raise RuntimeError("independent receipt disagrees")
            ldf=df(l,"left_id",dtype);rdf=df(r,"right_id",dtype)
            if not match:rdf=rdf.dropna(subset=["k","n"])
            joined=ldf.merge(rdf,on=["k","n"],how="inner" if inner else "left",sort=False)
            pairs=sorted((str(x),null if pd.isna(y) else str(y)) for x,y in joined[["left_id","right_id"]].itertuples(index=False,name=None))
            emitted=sorted(tuple(row) for row in list(csv.reader(io.StringIO(raw.decode("utf8"),newline="")))[1:])
            if pairs!=emitted:raise RuntimeError("native merge differs")
            result.append({"reverse":reverse,"dtype":dtype,"match_nulls":match,"inner":inner,"pairs":len(pairs)})
    return {"pandas":pd.__version__,"cases":result}


if __name__=="__main__":print(json.dumps(experiment(),indent=2,sort_keys=True))
