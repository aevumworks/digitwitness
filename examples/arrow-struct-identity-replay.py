"""Actual Arrow conversions checked against independently named source columns."""
import itertools
import json
from pathlib import Path
import sys
import pyarrow as pa
import numpy as np
import pandas as pd
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from arrow_struct_identity import rows_from_columns,assess,from_arrow

SCHEMAS={"ordinary":["a","b"],"unicode":["字段","é","e\u0301"],"single_nul":["a\0b"],
         "colliding_nul":["a\0b","a\0c"],"prefix_collision":["a","a\0b"],
         "leading_nul":["\0","\0b",""],"unicode_nul":["字段\0甲","字段\0乙","字段"]}
def observe():
    counts={}
    for schema,names in SCHEMAS.items():
        for validity,pattern in itertools.product(( [True]*4,[True,False,True,False],[False]*4),("small","nullable","large")):
            columns=[]
            for j in range(len(names)):
                columns.append({"small":[10*j+1,10*j+2,10*j+3,10*j+4],
                                "nullable":[None,10*j+2,None,10*j+4],
                                "large":[2**53+1+j,None,-2**63+j,2**63-1-j]}[pattern])
            expected=rows_from_columns(names,columns,validity)
            arr=pa.StructArray.from_arrays([pa.array(c,type=pa.int64()) for c in columns],names=names,
                                           mask=pa.array([not v for v in validity]))
            paths={"pylist":lambda:arr.to_pylist(),"numpy":lambda:arr.to_numpy(zero_copy_only=False).tolist(),
                   "asarray":lambda:np.asarray(arr).tolist(),"pandas":lambda:arr.to_pandas().tolist(),
                   "positional":lambda:from_arrow(arr)}
            for path,fn in paths.items():
                r=counts.setdefault(schema+"/"+path,dict(cases=0,rows=0,match=0,field_identity=0,row_or_value=0,type_only=0,errors=0))
                r["cases"]+=1
                try:actual=fn()
                except (ValueError,TypeError,pa.ArrowException):r["errors"]+=1;continue
                match=assess(expected,actual);r["rows"]+=match["rows"];r["match"]+=match["matches"]
                for x in match["differences"]:r[x["kind"]]+=1
    return {"arrow":pa.__version__,"numpy":np.__version__,"pandas":pd.__version__,"cases":counts}
if __name__=="__main__":print(json.dumps(observe(),sort_keys=True,indent=2))
