"""Verify union-of-keys and row values against pinned ordinary scalar JSONL sources."""
import argparse
import hashlib
import json
from pathlib import Path
MAX_BYTES=32*1024*1024

def unique(pairs):
    d={}
    for k,v in pairs:
        if k in d: raise ValueError("duplicate JSON key")
        d[k]=v
    return d

def read_json(raw):
    return json.loads(raw,object_pairs_hook=unique)

def scalar(v):
    return type(v) in (str,int,bool,type(None))

def key(v):
    if type(v) not in (str,int): raise ValueError("explicit scalar row identifier")
    return (type(v).__name__,v)

def review(plan,root,delivery):
    sources=plan["files"]; idcol=plan["id_column"]
    if not isinstance(idcol,str) or not idcol or not isinstance(sources,dict) or not sources or len(sources)>10000:
        raise ValueError("source roster")
    wanted={}; columns=set(); total=0
    for name,pin in sources.items():
        if not isinstance(name,str) or not name or Path(name).name!=name or name in (".","..") or "/" in name or "\\" in name:
            raise ValueError("ordinary source basename")
        path=Path(root)/name
        if path.is_symlink() or not path.is_file(): raise ValueError("ordinary source file")
        size=path.stat().st_size; total+=size
        if total>MAX_BYTES: raise ValueError("source budget")
        raw=path.read_bytes()
        if len(raw)!=size or hashlib.sha256(raw).hexdigest()!=pin: raise ValueError("source digest")
        for line in raw.splitlines():
            if not line.strip(): continue
            row=read_json(line)
            if not isinstance(row,dict) or not all(scalar(v) for v in row.values()): raise ValueError("flat scalar records")
            k=key(row[idcol])
            if k in wanted: raise ValueError("duplicate source row")
            wanted[k]=row; columns.update(row)
            if len(wanted)>100000: raise ValueError("row budget")
    declared=delivery["columns"]; obs=delivery["rows"]
    if not isinstance(declared,list) or any(type(x) is not str for x in declared) or len(set(declared))!=len(declared) or not isinstance(obs,list) or len(obs)>100000:
        raise ValueError("explicit observed columns and rows")
    actual={}
    for row in obs:
        if not isinstance(row,dict) or set(row)!=set(declared) or not all(scalar(v) for v in row.values()): raise ValueError("column declaration differs from row")
        k=key(row[idcol])
        if k in actual: raise ValueError("duplicate delivered row")
        actual[k]=row
    missing=sorted(columns-set(declared)); extra=sorted(set(declared)-columns)
    def exact(a,b):return type(a) is type(b) and a==b
    wrong=sum(any(not exact(wanted[k].get(c),actual[k][c]) for c in columns&set(declared)) for k in wanted.keys()&actual.keys())
    missrows=len(wanted.keys()-actual.keys()); extrarows=len(actual.keys()-wanted.keys())
    return {"matched":not(missing or extra or wrong or missrows or extrarows),"missing_columns":missing,"extra_columns":extra,
            "expected_rows":len(wanted),"delivered_rows":len(actual),"missing_rows":missrows,"extra_rows":extrarows,"wrong_rows":wrong}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("plan",type=Path);p.add_argument("source_dir",type=Path);p.add_argument("delivery",type=Path);p.add_argument("--plan-sha256",required=True)
    a=p.parse_args()
    try:
        if a.plan.stat().st_size>MAX_BYTES or a.delivery.stat().st_size>MAX_BYTES: raise ValueError("budget")
        raw=a.plan.read_bytes()
        if hashlib.sha256(raw).hexdigest()!=a.plan_sha256: raise ValueError("plan pin")
        out=review(read_json(raw),a.source_dir,read_json(a.delivery.read_bytes()))
    except (OSError,ValueError,TypeError,KeyError):
        p.exit(2,"invalid or unavailable JSONL roster evidence\n")
    print(json.dumps(out,sort_keys=True))
    return int(not out["matched"])
if __name__=="__main__": raise SystemExit(main())
