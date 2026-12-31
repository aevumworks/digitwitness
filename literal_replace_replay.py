"""Native pandas study; all inputs are synthetic, no service or private data."""
import itertools
import json
import warnings
from collections import Counter
import pandas as pd
from literal_replace_receipt import review

VALUES=["aaa","aAa","Ａa","a.b","a..a","中文a","",None,"A.A",".aa","x","a\\a"]
DTYPES=["object","string[python]","string[pyarrow]"]
PATTERNS=["a",".","a."]
REPLACEMENTS=["X",r"\n",r"\1",r"\g<0>"]

def run():
    results=[]
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        for dtype,pattern,replacement,n,case in itertools.product(DTYPES,PATTERNS,REPLACEMENTS,[0,1,2,-1],[True,False]):
            plan={"pattern":pattern,"replacement":replacement,"n":n,
                  "case_mode":"sensitive" if case else "ascii-insensitive",
                  "rows":[{"id":str(i),"text":v} for i,v in enumerate(VALUES)]}
            series=pd.Series(VALUES,dtype=dtype)
            try:
                native=series.str.replace(pattern,replacement,n=n,regex=False,case=case).tolist()
            except Exception as exc:
                status="error:"+type(exc).__name__
                finding=None
            else:
                observed=[{"id":str(i),"text":None if pd.isna(v) else v} for i,v in enumerate(native)]
                finding=review(plan,observed)
                status="match" if finding["matched"] else "different"
            results.append({"dtype":dtype,"pattern":pattern,"replacement":replacement,"n":n,"case":case,
                            "status":status,"changed_ids":finding["changed_ids"] if finding else None})
    return {"pandas":pd.__version__,"case_count":len(results),"rows_per_case":len(VALUES),
            "status_counts":dict(Counter(c["status"] for c in results)),
            "zero_limit_status_counts":dict(Counter(c["status"] for c in results if c["n"]==0)),
            "cases":results}

if __name__=="__main__":print(json.dumps(run(),ensure_ascii=True,sort_keys=True))
