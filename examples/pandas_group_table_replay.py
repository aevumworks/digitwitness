"""Native pandas composite grouping and CSV receiver fidelity."""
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
SOURCE=[
    ("a|b","c",10),("a","b|c",20),("","NA",3),(NULL,"NA",5),("東京","2026",None),
    ("A","2026",9223372036854775807),("A","2026",1),("A","2027",0)]
def encode(header,rows):
    f=io.StringIO(newline="");w=csv.writer(f,lineterminator="\r\n");w.writerow(header)
    w.writerows([NULL if x is None or pd.isna(x) else x for x in row] for row in rows);return f.getvalue().encode()

def replay():
    source=encode(["team","period","cents"],SOURCE);pin=hashlib.sha256(source).hexdigest()
    with TemporaryDirectory() as tmp:
        root=Path(tmp);a=root/"source.csv";b=root/"summary.csv";roundtrip=root/"roundtrip.csv";alter=root/"altered.csv"
        a.write_bytes(source)
        policy=["--group-key","team","--group-key","period","--amount","cents","--require-source-sha256",pin]
        def call(args,status):
            p=subprocess.run([sys.executable,"-S","-B",str(ROOT/"grouped_integer_table.py"),*map(str,args)],capture_output=True,timeout=30)
            assert p.returncode==status,(p.returncode,p.stdout,p.stderr)
            return json.loads(p.stdout) if p.stdout else None
        export=call(["export",a,*policy,"--out",b],0)
        before=b.read_bytes()
        verified=call(["review",a,b,*policy],0)
        assert verified["policy_sha256"]==export["policy_sha256"]
        # Pandas default NA recognition aliases empty/NA field content.
        naive=pd.read_csv(b);naive.to_csv(alter,index=False)
        corrupted=call(["review",a,alter,*policy],1)
        exact=pd.read_csv(b,dtype=str,keep_default_na=False);exact.to_csv(roundtrip,index=False)
        accepted=call(["review",a,roundtrip,*policy],0)
        # Independent native tuple grouping with Python arbitrary integers.
        df=pd.read_csv(a,dtype=str,keep_default_na=False)
        rows=[]
        for (team,period),g in df.groupby(["team","period"],sort=False,dropna=False):
            values=[int(x) for x in g.cents if x!=NULL]
            rows.append((team,period,len(g),len(values),sum(values) if values else NULL))
        candidate=root/"independent.csv";candidate.write_bytes(encode(["team","period","row_count","value_count","amount_sum"],rows))
        independent=call(["review",a,candidate,*policy],0)
        # Naive delimiter concat aliases the two different key tuples.
        alias=int(df["team"].str.cat(df["period"],sep="|").nunique())
        assert alias==export["groups"]-1
        call(["export",a,*policy,"--out",b],2);assert b.read_bytes()==before and a.read_bytes()==source
        return {"pandas":pd.__version__,"source_rows":verified["source_rows"],"distinct_tuple_groups":export["groups"],
                "delimited_key_groups":alias,"default_receiver_match":corrupted["matched"],
                "explicit_text_receiver_match":accepted["matched"],"independent_pandas_tuple_match":independent["matched"],
                "existing_output_exit":2,"originals_unchanged":True}
if __name__=="__main__":print(json.dumps(replay(),sort_keys=True,indent=2))
