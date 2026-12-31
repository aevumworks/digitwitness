"""Native pandas two-key join identity experiments with ordinary synthetic rows."""
from itertools import product
import json
from left_join_pair_receipt import expected,review

def replay():
    import pandas as pd
    def frame(rows,dtype,side):
        second=[r["key"][1] for r in rows]
        if dtype=="datetime":
            second=pd.to_datetime([None if v is None else f"2026-02-{v:02}" for v in second])
        elif dtype=="nullable-int":second=pd.array(second,dtype="Int64")
        elif dtype=="string":second=pd.array([None if v is None else str(v) for v in second],dtype=pd.StringDtype(storage="python"))
        elif dtype=="object":second=pd.Series(second,dtype="object")
        else:raise ValueError(dtype)
        first=pd.Series([r["key"][0] for r in rows],dtype="object")
        return pd.DataFrame({"a":first,"b":second,side:[r["id"] for r in rows]})
    totals={route:{"cases":0,"exact":0,"wrong":0,"errors":0,"missing":0,"extra":0,"same_count_wrong":0} for route in ("left-join","inner-join","left-merge")}
    errors={}
    samples=[]
    for dtype,reverse_left,reverse_right,duplicates,sort,both_null in product(("datetime","nullable-int","string","object"),(False,True),(False,True),(False,True),(False,True),(False,True)):
        left=[{"id":"l0","key":["ann",None]},{"id":"l1","key":["ann",1]},{"id":"l2","key":["bob",None]},{"id":"l3","key":["new",2]}]
        right=[{"id":"r0","key":["ann",None]},{"id":"r1","key":["ann",1]},{"id":"r2","key":["bob",2]}]
        if both_null:
            left.append({"id":"l4","key":[None,None]})
            right.append({"id":"r3","key":[None,None]})
        if duplicates:right.append({"id":"r4","key":["ann",None]})
        if reverse_left:left.reverse()
        if reverse_right:right.reverse()
        l=frame(left,dtype,"lid");r=frame(right,dtype,"rid")
        for route in totals:
            t=totals[route];t["cases"]+=1
            try:
                if route=="left-merge":joined=l.merge(r,on=["a","b"],how="left",sort=sort)
                else:joined=l.join(r.set_index(["a","b"]),on=["a","b"],how="inner" if route=="inner-join" else "left",sort=sort)
            except (ValueError,TypeError,KeyError,IndexError) as e:
                t["errors"]+=1
                k=route+"/"+dtype+"/"+type(e).__name__;errors[k]=errors.get(k,0)+1
                continue
            pairs=[[str(a),None if pd.isna(b) else str(b)] for a,b in zip(joined.lid,joined.rid)]
            inner=route=="inner-join"
            receipt=review(left,right,True,pairs,inner=inner)
            t["exact"]+=receipt["accepted"];t["wrong"]+=not receipt["accepted"]
            t["missing"]+=receipt["missing_occurrences"];t["extra"]+=receipt["extra_occurrences"]
            t["same_count_wrong"]+=not receipt["accepted"] and receipt["expected_pairs"]==receipt["observed_pairs"]
            if not receipt["accepted"] and len(samples)<6:
                samples.append({"dtype":dtype,"route":route,"left":left,"right":right,"observed":pairs,"receipt":receipt})
    return {"pandas":pd.__version__,"routes":totals,"errors":errors,"examples":samples}
if __name__=="__main__": print(json.dumps(replay(),sort_keys=True))
