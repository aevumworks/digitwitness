"""Independent binding and scalar result receipt for a two-branch subtraction graph."""
import argparse,hashlib,json,re
from pathlib import Path
from scalar_table_search import read

def name(v):
    if type(v) is not str or not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]{0,127}",v):
        raise ValueError("bounded explicit graph identifier")
    return v

def integer(v):
    if type(v) is not int or not -(2**62)<=v<2**62:
        raise ValueError("bounded exact scalar")
    return v

def expected(plan):
    if type(plan) is not dict or set(plan)!={"inputs","initializers","then","else","prefix","rename_nodes"}:
        raise ValueError("explicit original graph binding")
    inputs,init,then,els,prefix,rename=(plan[k] for k in ("inputs","initializers","then","else","prefix","rename_nodes"))
    if type(inputs) is not dict or len(inputs)!=2 or type(init) is not dict or len(init)!=2 or type(rename) is not bool:
        raise ValueError("two inputs and two initializers")
    name(prefix)
    vals={}
    for d in (inputs,init):
        for k,v in d.items():
            name(k);integer(v)
            if k=="cond" or k in vals:raise ValueError("unique original names")
            vals[k]=v
    for row in (then,els):
        if type(row) is not list or len(row)!=2 or any(name(k) not in vals for k in row):
            raise ValueError("two explicit lexical references")
    return dict(input_names=[prefix+"cond"]+[prefix+k for k in inputs],
                initializer_names=[prefix+k for k in init],
                then_inputs=[prefix+k for k in then],else_inputs=[prefix+k for k in els],
                node_names=[prefix+k if rename else k for k in ("outer","yes_sub","no_sub")],
                checker=True,results=[vals[then[0]]-vals[then[1]],vals[els[0]]-vals[els[1]]])

def review(plan,observed):
    want=expected(plan)
    if type(observed) is not dict or set(observed)!=set(want) or type(observed["checker"]) is not bool:
        raise ValueError("explicit captured branch graph")
    for key in ("input_names","initializer_names","then_inputs","else_inputs","node_names"):
        row=observed[key]
        if type(row) is not list or len(row)>32:raise ValueError("bounded name roster")
        for v in row:name(v)
    result=observed["results"]
    if result is not None:
        if type(result) is not list or len(result)!=2 or any(type(x) is not int for x in result):raise ValueError("two exact results")
    owners={k:"input" for k in observed["input_names"]}
    for k in observed["initializer_names"]:
        if k in owners:raise ValueError("ambiguous captured declaration")
        owners[k]="initializer"
    wantowners={k:"input" for k in want["input_names"]}
    wantowners.update({k:"initializer" for k in want["initializer_names"]})
    changed_roles=[]
    for branch in ("then_inputs","else_inputs"):
        for i,(a,b) in enumerate(zip(want[branch],observed[branch])):
            if wantowners[a]!=owners.get(b):
                changed_roles.append({"branch":branch,"operand":i,"expected":wantowners[a],"observed":owners.get(b)})
    changed=[k for k in want if observed[k]!=want[k]]
    return dict(matched=not changed,changed_fields=changed,changed_roles=changed_roles,expected_results=want["results"])

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("plan",type=Path);p.add_argument("observed",type=Path)
    p.add_argument("--plan-sha256",required=True);a=p.parse_args()
    try:
        raw,plan=read(a.plan)
        if hashlib.sha256(raw).hexdigest()!=a.plan_sha256:raise ValueError("approved plan pin")
        _,obs=read(a.observed);r=review(plan,obs)
    except (ValueError,TypeError,OSError,RecursionError):p.exit(2,"branch binding evidence unavailable\n")
    print(json.dumps(r,sort_keys=True));return int(not r["matched"])
if __name__=="__main__":raise SystemExit(main())
