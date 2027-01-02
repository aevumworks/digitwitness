"""Exact nullable integer aligned addition with an explicit independent roster."""
from decimal import Decimal,InvalidOperation


def expected(left,right):
    """Input maps row IDs -> maps column IDs -> Python integers or None."""
    if any(type(t) is not dict for t in (left,right)) or not (left or right):raise ValueError("explicit row roster required")
    for table in (left,right):
        if any(type(k) is not str or type(v) is not dict for k,v in table.items()):raise ValueError("invalid row map")
        if any(type(c) is not str for v in table.values() for c in v):raise ValueError("invalid column identity")
    rows=sorted(set(left)|set(right))
    columns=sorted({c for table in (left,right) for row in table.values() for c in row})
    if not columns or len(rows)*len(columns)>100000:raise ValueError("empty or excessive cell roster")
    result=[]
    for r in rows:
        for c in columns:
            a=left.get(r,{}).get(c);b=right.get(r,{}).get(c)
            if any(x is not None and type(x) is not int for x in (a,b)):raise ValueError("nullable integers required")
            result.append({"row":r,"column":c,"value":None if a is None and b is None else str((a or 0)+(b or 0))})
    return result


def audit(left,right,actual,dtype):
    want={(x["row"],x["column"]):x["value"] for x in expected(left,right)}
    got={}
    if type(actual) is not list:raise ValueError("capture roster required")
    for row in actual:
        if type(row) is not dict or set(row)!={"row","column","dtype","value"} or any(type(row[k]) is not str for k in ("row","column","dtype")) or (row["value"] is not None and type(row["value"]) is not str):raise ValueError("invalid captured cell")
        k=(row["row"],row["column"])
        if k in got:raise ValueError("duplicate captured cell")
        got[k]=row
    if set(want)!=set(got):raise ValueError("cell roster mismatch")
    errors=[]
    for k,v in want.items():
        o=got[k];g=o["value"]
        try: equal=(v is None and g is None) or (v is not None and g is not None and Decimal(v)==Decimal(g))
        except InvalidOperation:equal=False
        if not equal or o["dtype"]!=dtype:
            errors.append(dict(row=k[0],column=k[1],value_matches=equal,dtype_matches=o["dtype"]==dtype))
    return errors

def main():
    import argparse,hashlib,json
    from pathlib import Path
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("plan",type=Path);p.add_argument("capture",type=Path)
    p.add_argument("--sha256",required=True);a=p.parse_args()
    def load(path,pin=None):
        with path.open("rb") as f:raw=f.read(2*1024*1024+1)
        if len(raw)>2*1024*1024 or (pin and hashlib.sha256(raw).hexdigest()!=pin):raise ValueError("input size or plan digest")
        def unique(pairs):
            out={}
            for k,v in pairs:
                if k in out:raise ValueError("duplicate key")
                out[k]=v
            return out
        return json.loads(raw,object_pairs_hook=unique)
    try:
        plan=load(a.plan,a.sha256)
        if set(plan)!={"left","right","dtype"} or plan["dtype"] not in ("Int64","UInt64"):
            raise ValueError("explicit nullable integer plan")
        errors=audit(plan["left"],plan["right"],load(a.capture),plan["dtype"])
    except (ValueError,TypeError,KeyError,AttributeError,OSError):
        print(json.dumps({"accepted":False,"error":"unavailable or invalid evidence"}));return 2
    print(json.dumps({"accepted":not errors,"errors":errors}));return int(bool(errors))

if __name__=="__main__":raise SystemExit(main())
