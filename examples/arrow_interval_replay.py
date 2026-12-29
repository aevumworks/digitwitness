"""Actual Arrow calendar intervals: normal bridges versus literal slot projection."""
import json
from arrow_interval_exact import export_interval,review


def run():
    import pandas as pd
    import pyarrow as pa
    rows_by_type={
        "month_interval":[(1,),None,(-2147483648,),(2147483647,),(-1,),(0,)],
        "day_time_interval":[(1,2),(0,-1),None,(-2147483648,2147483647),(2147483647,-2147483648),(0,86400001)],
        "month_day_nano_interval":[(1,0,0),(0,30,0),None,(-1,31,-1),(0,0,9223372036854775807),
                                   (0,0,-9223372036854775808),(0,0,-1234)]}
    results=[]
    for name,rows in rows_by_type.items():
        factory=getattr(pa,name,None)
        if factory is None:
            results.append({"type":name,"available":False})
            continue
        typ=factory()
        base=pa.array(rows*3,type=typ)
        for layout,array,source in (("full",base,rows*3),
                ("slice",base.slice(7,5),(rows*3)[7:12]),
                ("chunks",pa.chunked_array([base.slice(7,5),base.slice(0,0),base.slice(1,4)],type=typ),
                    (rows*3)[7:12]+(rows*3)[1:5])):
            approved={"type":name,"rows":[None if x is None else [str(v) for v in x] for x in source]}
            raw=export_interval(array)
            if not review(approved,raw)["matched"]:raise ValueError("buffer fidelity")
            actual={"type":name,"rows":[None if x is None else [str(v) for v in x] for x in array.to_pylist()]}
            if not review(approved,actual)["matched"]:raise ValueError("scalar fidelity")
            for bridge,convert in (("numpy",lambda:array.to_numpy(zero_copy_only=False)),
                    ("pandas",array.to_pandas),("arrow_dtype",lambda:array.to_pandas(types_mapper=pd.ArrowDtype)),("pylist",array.to_pylist)):
                try:
                    projected=convert()
                    returned=pa.array(projected,type=typ)
                except pa.ArrowNotImplementedError:
                    status="unsupported"
                else:
                    status="exact" if review(approved,export_interval(returned))["matched"] else "different"
                results.append({"type":name,"layout":layout,"bridge":bridge,"status":status})
            results.append({"type":name,"layout":layout,"bridge":"buffer","status":"exact"})
    return {"pyarrow":pa.__version__,"pandas":pd.__version__,"results":results}


if __name__=="__main__":
    print(json.dumps(run(),sort_keys=True,indent=2))
