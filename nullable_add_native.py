"""Actual Pandas DataFrame alignment, versus explicit nullable integer construction."""
import json
import pandas as pd
from nullable_add_receipt import expected,audit

def frame(data,dtype):
    return pd.DataFrame({col:pd.Series({row:vals.get(col) for row,vals in data.items()},dtype=dtype)
                        for col in sorted({key for vals in data.values() for key in vals})})

def capture(df):
    return [dict(row=r,column=c,dtype=str(df[c].dtype),value=None if pd.isna(df.loc[r,c]) else str(df.loc[r,c]))
            for r in df.index for c in df.columns]

def run():
    rows=[]
    for dtype in ("Int64","UInt64"):
        for base in (7,2**53+1,2**60+3):
            for variant in ("shared","disjoint","mixed"):
                a={"a":{"x":base},"b":{"x":None},"c":{"x":base+2}}
                b={"b":{("x" if variant=="shared" else "y"):base+4},
                   "c":{("x" if variant=="shared" else "y"):None},
                   "d":{("x" if variant=="shared" else "y"):base+6}}
                if variant=="mixed": b["b"]["x"]=1;b["d"]["x"]=None
                native=frame(a,dtype).add(frame(b,dtype),fill_value=0)
                # Reconstruct from exact integer reference, not from a rounded pandas float.
                exact=expected(a,b);bycol={}
                for r in exact:bycol.setdefault(r["column"],{})[r["row"]]=None if r["value"] is None else int(r["value"])
                fixed=pd.DataFrame({c:pd.Series(v,dtype=dtype) for c,v in bycol.items()})
                obs=capture(native);control=capture(fixed)
                rows.append(dict(dtype=dtype,base=base,variant=variant,left=a,right=b,native=obs,control=control,
                                 native_errors=audit(a,b,obs,dtype),control_errors=audit(a,b,control,dtype)))
    return dict(pandas=pd.__version__,observations=rows)
if __name__=="__main__":print(json.dumps(run(),sort_keys=True,separators=(",",":")))
