"""Actual pandas fixed-width byte column selection on invented records."""
import json
import numpy as np
import pandas as pd
from fixed_byte_roster import physical,review


def study():
    rows=[]
    for width in (1,4,8,16):
        raw=[b"A".ljust(width,b"\0"),bytes(range(1,width+1)),bytes([255])*width,b"\0"*width]
        if width>2:raw[1]=b"B\0C".ljust(width,b"\0")
        values=np.frombuffer(b"".join(raw),dtype=f"S{width}").copy()
        ids=[f"r{i}" for i in range(len(raw))]
        plan={"width":width,"records":{k:b.hex() for k,b in zip(ids,raw)}}
        for mode in ("constructor","assignment"):
            if mode=="constructor":
                frame=pd.DataFrame({"binary":values},index=ids)
            else:
                frame=pd.DataFrame(index=ids)
                frame["binary"]=values
            selected=frame.select_dtypes(include=["object"])
            direct={k:physical(v,width).hex() for k,v in selected["binary"].items()} if "binary" in selected else {}
            declared={k:physical(v,width).hex() for k,v in frame["binary"].items()}
            rows.append({"width":width,"mode":mode,"dtype":str(frame["binary"].dtype),
                         "selected":list(selected.columns),"plan":plan,"selected_result":direct,"declared_result":declared,
                         "selected_pass":review(plan,direct)["matched"],"declared_pass":review(plan,declared)["matched"]})
    return {"version":pd.__version__,"rows":rows}


if __name__=="__main__":
    print(json.dumps(study(),sort_keys=True,indent=2))
