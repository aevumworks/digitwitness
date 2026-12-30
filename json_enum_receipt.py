"""Compare explicitly selected literal JSON scalar arrays using exact numbers."""
import argparse
from decimal import Decimal
import hashlib
import json
from pathlib import Path
import re

from json_decimal_receipt import MAX_BYTES,number,constant,unique


def parse(raw):
    if not isinstance(raw,bytes) or not 1<=len(raw)<=MAX_BYTES:
        raise ValueError("bounded JSON required")
    return json.loads(raw.decode("utf8"),parse_int=number,parse_float=number,
                      parse_constant=constant,object_pairs_hook=unique)


def pointer(path):
    if not isinstance(path,str) or not path.startswith("/") or len(path)>1024 or re.search(r"~(?![01])",path):
        raise ValueError("explicit JSON pointer required")
    parts=[p.replace("~1","/").replace("~0","~") for p in path[1:].split("/")]
    if len(parts)>32:raise ValueError("pointer depth")
    return parts


def locate(doc,parts):
    for key in parts:
        if isinstance(doc,dict):
            doc=doc[key]
        elif isinstance(doc,list) and re.fullmatch(r"0|[1-9][0-9]{0,5}",key):
            doc=doc[int(key)]
        else:raise KeyError("pointer unavailable")
    return doc


def scalar(v):
    if type(v) is Decimal:return ("number",v)
    if type(v) is str:return ("string",v)
    if type(v) is bool:return ("boolean",v)
    if v is None:return ("null",None)
    raise ValueError("scalar array required")


def array(value):
    if not isinstance(value,list) or not 1<=len(value)<=4096:
        raise ValueError("bounded nonempty scalar array required")
    return [scalar(v) for v in value]


def review(approved,delivered,pin,pointers):
    if hashlib.sha256(approved).hexdigest()!=pin:
        raise ValueError("approved digest mismatch")
    if not isinstance(pointers,list) or not 1<=len(pointers)<=32 or len(set(pointers))!=len(pointers):
        raise ValueError("distinct selected pointers required")
    a,b=parse(approved),parse(delivered)
    rows=[]
    for path in pointers:
        parts=pointer(path)
        expected=array(locate(a,parts))
        try:observed=array(locate(b,parts))
        except (KeyError,IndexError,ValueError):
            rows.append({"pointer":path,"status":"unavailable","expected_count":len(expected)})
            continue
        changed=[i for i,(x,y) in enumerate(zip(expected,observed)) if x!=y]
        rows.append({"pointer":path,"status":"match" if not changed and len(expected)==len(observed) else "different",
                     "expected_count":len(expected),"observed_count":len(observed),"changed_indices":changed})
    return {"scope":"selected_ordered_json_scalar_arrays","matched":all(r["status"]=="match" for r in rows),
            "approved_sha256":pin,"arrays":rows}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("approved",type=Path);p.add_argument("received",type=Path)
    p.add_argument("--require-approved-sha256",required=True);p.add_argument("--pointer",action="append",required=True)
    a=p.parse_args()
    def read(path):
        with path.open("rb") as f:return f.read(MAX_BYTES+1)
    try:r=review(read(a.approved),read(a.received),a.require_approved_sha256,a.pointer)
    except (OSError,ValueError,TypeError,KeyError,IndexError,RecursionError):p.exit(2,"JSON scalar array evidence unavailable\n")
    print(json.dumps(r,sort_keys=True));return int(not r["matched"])


if __name__=="__main__":raise SystemExit(main())
