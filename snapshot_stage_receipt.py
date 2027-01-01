"""Independent row oracle for explicit simultaneous integer-column stages."""
import argparse
import json
from pathlib import Path

def evaluate(rows,stages):
    if type(rows) is not list or not 1<=len(rows)<=10000 or type(stages) is not list or not 1<=len(stages)<=32:
        raise ValueError("bounded rows and stages required")
    if type(rows[0]) is not dict or not rows[0]:raise ValueError("explicit columns required")
    names=set(rows[0])
    if len(names)>128 or any(type(k) is not str or not k or len(k)>128 for k in names):raise ValueError("column budget")
    def integer(v):
        if v is not None and (type(v) is not int or abs(v)>10**12):raise ValueError("bounded integer or null")
        return v
    for r in rows:
        if type(r) is not dict or set(r)!=names:raise ValueError("row roster changed")
        for v in r.values():integer(v)
    output=[dict(r) for r in rows]
    for stage in stages:
        if type(stage) is not dict or not stage or len(stage)>128:raise ValueError("stage roster")
        for key,expr in stage.items():
            if type(key) is not str or not key or len(key)>128 or type(expr) is not list or not expr:raise ValueError("expression")
            op=expr[0]
            if op=="literal" and len(expr)==2:integer(expr[1])
            elif op=="column" and len(expr)==2 and type(expr[1]) is str and expr[1] in names:pass
            elif op=="add" and len(expr)==3 and all(type(k) is str and k in names for k in expr[1:]):pass
            elif op=="offset" and len(expr)==3 and type(expr[1]) is str and expr[1] in names and type(expr[2]) is int:integer(expr[2])
            else:raise ValueError("unsupported or unavailable input expression")
        next_rows=[]
        for old in output:
            updated=dict(old)
            for name,expr in stage.items():
                op=expr[0]
                if op=="literal":v=expr[1]
                elif op=="column":v=old[expr[1]]
                else:
                    a=old[expr[1]];b=old[expr[2]] if op=="add" else expr[2]
                    v=None if a is None or b is None else integer(a+b)
                updated[name]=v
            next_rows.append(updated)
        names.update(stage)
        if len(names)>128:raise ValueError("output column budget")
        output=next_rows
    return output

def receipt(rows,stages,actual):
    expected=evaluate(rows,stages)
    if type(actual) is not list or len(actual)!=len(expected):return {"matched":False,"reason":"row-count"}
    mismatches=[]
    for i,(a,b) in enumerate(zip(expected,actual)):
        if type(b) is not dict or set(a)!=set(b):
            mismatches.append({"row":i,"reason":"column-roster"});continue
        for k in a:
            if a[k]!=b[k] or type(a[k]) is not type(b[k]):mismatches.append({"row":i,"column":k,"expected":a[k],"actual":b[k]})
    return {"matched":not mismatches,"mismatches":mismatches}

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("plan",type=Path);p.add_argument("delivered",type=Path);a=p.parse_args()
    try:
        def read(path):
            with path.open("rb") as f:raw=f.read(4*1024*1024+1)
            if len(raw)>4*1024*1024:raise ValueError("file budget")
            return json.loads(raw)
        plan=read(a.plan)
        if type(plan) is not dict or set(plan)!={"rows","stages"}:raise ValueError("plan")
        r=receipt(plan["rows"],plan["stages"],read(a.delivered))
    except (ValueError,TypeError,OSError,RecursionError):p.exit(2,"Snapshot stage evidence unavailable\n")
    print(json.dumps(r,sort_keys=True));return int(not r["matched"])
if __name__=="__main__":raise SystemExit(main())
