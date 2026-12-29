"""Literal Arrow calendar interval fields, preserving validity and signed widths."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import struct
import sys

TYPES={"month_interval":("i",(32,)),
       "day_time_interval":("ii",(32,32)),
       "month_day_nano_interval":("iiq",(32,32,64))}
MAX_ROWS=100000
MAX_BYTES=16*1024*1024
DECIMAL=re.compile(r"-?(?:0|[1-9][0-9]*)\Z")


def export_interval(array):
    import pyarrow as pa
    if not isinstance(array,(pa.Array,pa.ChunkedArray)) or str(array.type) not in TYPES:
        raise TypeError("plain Arrow interval array required")
    if sys.byteorder!="little" or len(array)>MAX_ROWS:
        raise ValueError("unsupported byte order or row budget")
    fmt,_=TYPES[str(array.type)]
    fmt="<"+fmt
    width=struct.calcsize(fmt)
    rows=[]
    for chunk in array.chunks if isinstance(array,pa.ChunkedArray) else [array]:
        if not len(chunk):continue
        valid,data=chunk.buffers()
        if data is None or len(data)<(chunk.offset+len(chunk))*width:
            raise ValueError("interval buffer extent")
        if valid is not None and len(valid)<(chunk.offset+len(chunk)+7)//8:
            raise ValueError("validity extent")
        bitmap=memoryview(valid).cast("B") if valid is not None else None
        nulls=0
        for i in range(chunk.offset,chunk.offset+len(chunk)):
            if bitmap is not None and not (bitmap[i//8] & (1<<(i%8))):
                rows.append(None);nulls+=1
            else:
                rows.append([str(v) for v in struct.unpack_from(fmt,data,i*width)])
        if nulls!=chunk.null_count:
            raise ValueError("interval validity disagreement")
    if len(rows)!=len(array):
        raise ValueError("chunk length disagreement")
    return {"type":str(array.type),"rows":rows}


def validate(obj):
    if type(obj) is not dict or set(obj)!={"type","rows"} or type(obj["type"]) is not str or obj["type"] not in TYPES:
        raise ValueError("interval declaration")
    widths=TYPES[obj["type"]][1]
    rows=obj["rows"]
    if type(rows) is not list or len(rows)>MAX_ROWS:
        raise ValueError("row budget")
    for row in rows:
        if row is None:continue
        if type(row) is not list or len(row)!=len(widths):
            raise ValueError("interval field count")
        for v,bits in zip(row,widths):
            if type(v) is not str or len(v)>20 or not DECIMAL.fullmatch(v) or v=="-0":
                raise ValueError("canonical decimal string required")
            if not -(1<<(bits-1))<=int(v)<(1<<(bits-1)):
                raise ValueError("interval field range")
    return obj


def review(approved, observed):
    a,b=validate(approved),validate(observed)
    different=[i for i,(x,y) in enumerate(zip(a["rows"],b["rows"])) if x!=y]
    return {"matched":a["type"]==b["type"] and len(a["rows"])==len(b["rows"]) and not different,
            "type_matches":a["type"]==b["type"],"expected_rows":len(a["rows"]),
            "observed_rows":len(b["rows"]),"different_common_rows":len(different),
            "first_different_rows":different[:16]}


def unique_object(pairs):
    out={}
    for k,v in pairs:
        if k in out:raise ValueError("duplicate key")
        out[k]=v
    return out


def read(path):
    with path.open("rb") as f:
        raw=f.read(MAX_BYTES+1)
    if len(raw)>MAX_BYTES:raise ValueError("input budget")
    return raw


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("approved",type=Path);p.add_argument("observed",type=Path)
    p.add_argument("--require-approved-sha256",required=True)
    a=p.parse_args()
    try:
        raw=read(a.approved)
        if hashlib.sha256(raw).hexdigest()!=a.require_approved_sha256:
            raise ValueError("unapproved source")
        got=read(a.observed)
        result=review(json.loads(raw,object_pairs_hook=unique_object),json.loads(got,object_pairs_hook=unique_object))
        result["approved_sha256"]=a.require_approved_sha256
        result["observed_sha256"]=hashlib.sha256(got).hexdigest()
    except (ValueError,TypeError,OSError,UnicodeError,RecursionError):
        p.exit(2,"interval evidence unavailable\n")
    print(json.dumps(result,sort_keys=True))
    return int(not result["matched"])


if __name__=="__main__":
    raise SystemExit(main())
