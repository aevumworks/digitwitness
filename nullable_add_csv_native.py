"""Independently read actual pinned CSV delivery with two Pandas releases."""
import json,sys
from pathlib import Path
import pandas as pd
from nullable_add_csv import sha
from nullable_add_receipt import audit

def run(d):
    sources=[]
    for name in ("left.csv","right.csv","delivered.csv"):
        # All ID and numeric column semantics deliberately supplied to the real reader.
        header=pd.read_csv(d/name,nrows=0).columns
        dtype={k:("string" if k=="id" else "Int64") for k in header}
        f=pd.read_csv(d/name,dtype=dtype,keep_default_na=False,na_values=[""]).set_index("id")
        if name!="delivered.csv":
            sources.append({str(r):{str(c):None if pd.isna(f.loc[r,c]) else int(f.loc[r,c]) for c in f.columns} for r in f.index})
        else:
            actual=[dict(row=str(r),column=str(c),dtype=str(f[c].dtype),value=None if pd.isna(f.loc[r,c]) else str(f.loc[r,c])) for r in f.index for c in f.columns]
    errors=audit(*sources,actual,"Int64");assert not errors
    return dict(pandas=pd.__version__,cells=len(actual),delivery_sha256=sha((d/"delivered.csv").read_bytes()),errors=errors)
if __name__=="__main__":print(json.dumps(run(Path(sys.argv[1])),sort_keys=True,indent=2))
