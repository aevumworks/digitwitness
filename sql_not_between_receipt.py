"""Explicit signed-integer/NULL SQL NOT BETWEEN three-valued logic reference."""
MAX_ROWS=100000

def operand(v):
    if v is None or (type(v) is int and -(2**63)<=v<2**63):return v
    raise ValueError("signed int64 or NULL required")

def truth(value,lower,upper):
    v,a,b=map(operand,(value,lower,upper))
    left=None if v is None or a is None else v<a
    right=None if v is None or b is None else v>b
    if left is True or right is True:return True
    if left is False and right is False:return False
    return None

def partition(rows):
    # Caller provides already evaluated operands, not executable SQL.
    if type(rows) is not list or not rows or len(rows)>MAX_ROWS:
        raise ValueError("bounded nonempty approved operand roster")
    output={"true":[],"false":[],"unknown":[]};seen=set()
    for row in rows:
        if (type(row) is not dict or set(row)!={"id","value","lower","upper"}
                or type(row["id"]) is not str or not row["id"] or len(row["id"])>128 or row["id"] in seen):
            raise ValueError("literal unique row identity required")
        seen.add(row["id"])
        t=truth(row["value"],row["lower"],row["upper"])
        output["true" if t is True else "false" if t is False else "unknown"].append(row["id"])
    return {k:sorted(v) for k,v in output.items()}

def review(rows,observed):
    approved=partition(rows)
    if (type(observed) is not dict or set(observed)!=set(approved)
            or any(type(ids) is not list or len(ids)>MAX_ROWS or any(type(i) is not str for i in ids)
                   for ids in observed.values())):raise ValueError("explicit observed truth partition required")
    actual=[i for ids in observed.values() for i in ids]
    if len(actual)>MAX_ROWS or len(actual)!=len(set(actual)):raise ValueError("ambiguous observed row membership")
    differences={k:{"missing":sorted(set(approved[k])-set(observed[k])),
                    "extra":sorted(set(observed[k])-set(approved[k]))} for k in approved}
    return {"matched":all(not d["missing"] and not d["extra"] for d in differences.values()),
            "counts":{k:len(v) for k,v in approved.items()},"differences":differences}

def unique(pairs):
    data={}
    for k,v in pairs:
        if k in data:raise ValueError("duplicate JSON key")
        data[k]=v
    return data

def reject(_):raise ValueError("noninteger numeric tokens refused")

def main():
    import argparse,hashlib,json
    from pathlib import Path
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("approved",type=Path);p.add_argument("observed",type=Path)
    p.add_argument("--require-approved-sha256",required=True);a=p.parse_args()
    def read(path):
        with path.open("rb") as f:raw=f.read(8*1024*1024+1)
        if not 0<len(raw)<=8*1024*1024:raise ValueError("bounded JSON required")
        return raw
    try:
        source,capture=read(a.approved),read(a.observed)
        if hashlib.sha256(source).hexdigest()!=a.require_approved_sha256:
            raise ValueError("approved source digest differs")
        def load(raw):return json.loads(raw.decode("utf8"),object_pairs_hook=unique,
                                        parse_float=reject,parse_constant=reject)
        result=review(load(source),load(capture))
        result["approved_sha256"]=a.require_approved_sha256
        result["observed_sha256"]=hashlib.sha256(capture).hexdigest()
    except (ValueError,OSError,UnicodeError,RecursionError) as error:
        p.exit(2,"truth partition evidence unavailable ("+type(error).__name__+")\n")
    print(json.dumps(result,sort_keys=True));return int(not result["matched"])
if __name__=="__main__":raise SystemExit(main())
