"""Exact ordered column projection for inclusive named endpoints."""
import argparse
import csv
import json
from pathlib import Path

def check_names(names):
    if (type(names) is not list or len(names)>10000 or any(type(s) is not str or not s or "\0" in s or len(s)>1024 for s in names)
        or len(set(names))!=len(names)):
        raise ValueError("unique bounded named column roster required")
    return names

def expected_columns(names,start,stop,step):
    check_names(names)
    if type(step) is not int or not step or abs(step)>10000:raise ValueError("nonzero bounded integer step required")
    if any(x is not None and (type(x) is not str or x not in names) for x in (start,stop)):
        raise ValueError("unknown column endpoint")
    if not names:return []
    a=names.index(start) if start is not None else (0 if step>0 else len(names)-1)
    b=names.index(stop) if stop is not None else (len(names)-1 if step>0 else 0)
    return [names[i] for i in range(a,b+(1 if step>0 else -1),step)]

def receipt(names,start,stop,step,actual):
    check_names(actual)
    expected=expected_columns(names,start,stop,step)
    actual_set=set(actual);expected_set=set(expected)
    return {"matched":expected==actual,"expected":expected,"actual":actual,
            "missing":[s for s in expected if s not in actual_set],
            "unexpected":[s for s in actual if s not in expected_set]}

def read_header(path):
    if path.stat().st_size>4*1024*1024:raise ValueError("CSV file budget")
    with path.open("r",encoding="utf-8",newline="") as f:return next(csv.reader(f,strict=True))

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("source",type=Path);p.add_argument("delivered",type=Path)
    p.add_argument("--start");p.add_argument("--stop");p.add_argument("--step",type=int,required=True);a=p.parse_args()
    try:r=receipt(read_header(a.source),a.start,a.stop,a.step,read_header(a.delivered))
    except (ValueError,OSError,UnicodeError,StopIteration,csv.Error):p.exit(2,"Column projection evidence unavailable\n")
    print(json.dumps(r,sort_keys=True));return int(not r["matched"])
if __name__=="__main__":raise SystemExit(main())
