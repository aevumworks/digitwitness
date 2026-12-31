"""Native pandas grouped null-key join comparison with independent keyed-sum receipt."""
import itertools,json
import pandas as pd
from group_join_receipt import review

def run():
    rows=[]
    for reverse,sort,order in itertools.product((False,True),(False,True),itertools.permutations(("x",None,"y"))):
        src=[{"id":"s0","key":["x",1],"value":10},{"id":"s1","key":[None,1],"value":99},{"id":"s2","key":["x",1],"value":-3}]
        if reverse:src.reverse()
        left=[{"id":f"row{i}","key":[k,1]} for i,k in enumerate(order)]
        plan={"width":2,"include_null_groups":True,"match_nulls":True,"source":src,"left":left}
        a=pd.DataFrame([{"a":r["key"][0],"b":r["key"][1],"value":r["value"]} for r in src])
        b=pd.DataFrame([{"id":r["id"],"a":r["key"][0],"b":r["key"][1]} for r in left])
        g=a.groupby(["a","b"],dropna=False,sort=sort)["value"].sum().to_frame()
        outcomes={}
        for mode,o in (("join",b.join(g,on=["a","b"])),("merge",b.merge(g.reset_index(),on=["a","b"],how="left"))):
            result=[{"id":str(r.id),"value":None if pd.isna(r.value) else int(r.value)} for r in o.itertuples()]
            reviewed=review(plan,result);outcomes[mode]={"matched":reviewed["matched"],"changed_ids":reviewed["changed_ids"]}
        rows.append({"source_reversed":reverse,"group_sort":sort,"query_order":list(order),"outcomes":outcomes})
    return {"pandas":pd.__version__,"cases":rows,"join_mismatch_cases":sum(not r["outcomes"]["join"]["matched"] for r in rows),"merge_mismatch_cases":sum(not r["outcomes"]["merge"]["matched"] for r in rows)}
if __name__=="__main__":print(json.dumps(run(),sort_keys=True,indent=2))
