"""Capture the small native mixed-key demonstration (synthetic input only)."""
import argparse
import json
from pathlib import Path
import numpy as np
import pandas as pd

def capture(plan):
    l=pd.DataFrame({"k":np.array([r["key"] for r in plan["left"]],dtype="int64"),
                    "left_id":[r["id"] for r in plan["left"]]})
    r=pd.DataFrame({"k":np.array([float.fromhex(r["key"]) for r in plan["right"]],dtype="float64"),
                    "right_id":[r["id"] for r in plan["right"]]})
    out=l.merge(r,on="k",how=plan["how"])
    return [[str(i),None if pd.isna(j) else str(j)] for i,j in zip(out.left_id,out.right_id)]

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("plan",type=Path)
    print(json.dumps(capture(json.loads(p.parse_args().plan.read_bytes())),
                     ensure_ascii=True,separators=(",",":")))
