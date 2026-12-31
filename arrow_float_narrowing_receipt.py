"""Verify binary64 to binary32 delivery independently of Arrow's safe-cast flag."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import struct

MAX_ROWS=100_000
MAX_BYTES=16*1024*1024

def same(a,b):
    if a is None or b is None:return a is b
    if math.isnan(a) or math.isnan(b):return math.isnan(a) and math.isnan(b)
    return a==b and (a!=0.0 or math.copysign(1,a)==math.copysign(1,b))

def rounded(value):
    if value is None:return None
    if type(value) is not float:raise ValueError("binary64 float or null required")
    try:return struct.unpack(">f",struct.pack(">f",value))[0]
    except OverflowError:return math.copysign(math.inf,value)

def review(source,received,allow_rounding=False):
    if any(type(v) is not list or len(v)>MAX_ROWS for v in (source,received)):
        raise ValueError("bounded ordered value lists required")
    if any(v is not None and type(v) is not float for values in (source,received) for v in values):
        raise ValueError("float or null required")
    loss=[];wrong=[]
    for i,a in enumerate(source):
        target=rounded(a)
        if not same(a,target):loss.append(i)
        if i<len(received) and not same(target,received[i]):wrong.append(i)
    return {"source_rows":len(source),"received_rows":len(received),
            "precision_loss_rows":loss,"wrong_binary32_rows":wrong,
            "count_matches":len(source)==len(received),"allow_rounding":allow_rounding,
            "matched":len(source)==len(received) and not wrong and (allow_rounding or not loss)}

def read(path,kind,approved_pin=None):
    import pyarrow as pa
    with Path(path).open("rb") as f:
        data=f.read(MAX_BYTES+1)
    if len(data)>MAX_BYTES:raise ValueError("IPC size cap exceeded")
    if approved_pin is not None and hashlib.sha256(data).hexdigest()!=approved_pin:
        raise ValueError("approved source bytes mismatch")
    reader=pa.ipc.open_file(pa.BufferReader(data))
    schema=reader.schema
    if len(schema)!=1 or schema.field(0).type!=kind:raise ValueError("one exact typed column required")
    values=[]
    for i in range(reader.num_record_batches):
        batch=reader.get_batch(i)
        if len(values)+batch.num_rows>MAX_ROWS:raise ValueError("row cap exceeded")
        values.extend(batch.column(0).to_pylist())
    return schema.field(0).name,values

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("source",type=Path);p.add_argument("received",type=Path)
    p.add_argument("--require-approved-sha256",required=True)
    p.add_argument("--allow-rounding",action="store_true")
    a=p.parse_args(argv)
    try:
        import pyarrow as pa
        n,x=read(a.source,pa.float64(),a.require_approved_sha256)
        m,y=read(a.received,pa.float32())
        d=review(x,y,a.allow_rounding)
        d["column_name_matches"]=n==m
        d["matched"]=d["matched"] and n==m
    except Exception as exc:
        print(json.dumps({"status":"unavailable","reason":type(exc).__name__}));return 2
    print(json.dumps(d,sort_keys=True));return 0 if d["matched"] else 1

if __name__=="__main__":raise SystemExit(main())
