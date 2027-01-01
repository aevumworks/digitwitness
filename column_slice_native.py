"""Actual Polars named-column slice against a literal inclusive contract."""
import json
import hashlib
from collections import Counter
from column_slice_receipt import expected_columns,receipt

def replay():
    import polars as pl
    names=["a","B","销售","c","é","𠀀","last"]
    data={name:[i,i+20,None] for i,name in enumerate(names)}
    df=pl.DataFrame(data)
    result=[]
    for step in (-3,-2,-1,1,2,3):
        for start in [None]+names:
            for stop in [None]+names:
                expected=expected_columns(names,start,stop,step)
                # Independent path: explicitly ordered column name list,
                # checked against the original columns and values.
                chosen=df.select(expected)
                assert chosen.columns==expected and chosen.to_dict(as_series=False)=={n:data[n] for n in expected}
                native=df[:,slice(start,stop,step)]
                native_ok=native.columns==expected and native.to_dict(as_series=False)=={n:data[n] for n in expected}
                result.append({"start":start,"stop":stop,"step":step,"expected":expected,"native":native.columns,"native_ok":native_ok})
    return {"cases":result,"total":len(result),"mismatches":sum(not r["native_ok"] for r in result)}
def summary():
    full=replay()
    cases=full["cases"]
    selected=[r for r in cases if (r["start"],r["stop"],r["step"]) in
              [("c","a",-1),("B","a",-1),("B","B",-1),(None,"a",-1),("last","销售",-2),
              ("a","last",2),("销售","销售",1),(None,None,-1)]]
    return {"total":full["total"],"mismatches":full["mismatches"],
            "mismatches_by_step":dict(Counter(str(r["step"]) for r in cases if not r["native_ok"])),
            "cases_sha256":hashlib.sha256(json.dumps(cases,sort_keys=True,ensure_ascii=True,separators=(",",":")).encode()).hexdigest(),
            "selected":selected}

if __name__=="__main__":print(json.dumps(summary(),sort_keys=True,ensure_ascii=True,indent=2))
