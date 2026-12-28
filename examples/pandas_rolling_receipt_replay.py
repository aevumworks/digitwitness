"""Actual pandas coarse-time rolling output compared to exact integer oracle."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import pandas as pd
import numpy as np
from rolling_integer_receipt import review
from test_rolling_integer_receipt import source,candidate

def replay():
    times=[0,1,1,2,4];values=[2,3,-3,4,6]
    results=[]
    with TemporaryDirectory() as d:
        a=Path(d)/"source.csv";b=Path(d)/"candidate.csv"
        for unit,factor in (("s",10**9),("ms",10**6),("us",10**3)):
            original=pd.Series(values,index=pd.to_datetime(np.array(times,dtype="int64"),unit=unit).as_unit(unit))
            precise=original.copy();precise.index=precise.index.as_unit("ns")
            assert original.index.asi8.tolist()==times and precise.index.asi8.tolist()==[t*factor for t in times]
            data=source([t*factor for t in times],values);a.write_bytes(data);pin=hashlib.sha256(data).hexdigest()
            for window in (factor,factor+factor//2,2*factor):
                for mode,series in (("coarse",original),("ns",precise)):
                    rolling=series.rolling(f"{window}ns",closed="right")
                    counts=rolling.count().tolist();sums=rolling.sum().tolist()
                    assert all(x.is_integer() for x in counts+sums)
                    payload=candidate([(f"e{i}",(int(n),int(v))) for i,(n,v) in enumerate(zip(counts,sums))])
                    b.write_bytes(payload)
                    result=review(data,payload,pin,window)
                    cmd=[sys.executable,"-S","-B","-m","rolling_integer_receipt",str(a),str(b),"--require-source-sha256",pin,"--window-ns",str(window)]
                    p=subprocess.run(cmd,capture_output=True,timeout=15);assert json.loads(p.stdout)==result
                    bad=mode=="coarse" and window==factor+factor//2
                    assert p.returncode==int(bad) and result["matched"]==(not bad)
                    count_bad=sum("window_count" in row["fields"] for row in result["different_rows"])
                    sum_bad=sum("window_sum" in row["fields"] for row in result["different_rows"])
                    results.append({"unit":unit,"window_ns":window,"mode":mode,"count_mismatches":count_bad,
                                    "sum_mismatches":sum_bad,"receipt_matched":result["matched"]})
                    assert a.read_bytes()==data and b.read_bytes()==payload
    return {"pandas":pd.__version__,"numpy":np.__version__,"cases":results,"rows_per_case":5}
if __name__=="__main__":print(json.dumps(replay(),sort_keys=True))
