"""Actual raw-word captures from controlled Arrow/NumPy source and result mutation."""
import hashlib
import json
from pathlib import Path
import sys
import numpy as np
import pyarrow as pa
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from arrow_snapshot_ownership import owned_snapshot

def encode(x):return (json.dumps(x,sort_keys=True,separators=(",",":"))+"\n").encode()
def raw_words(a):return a.view(np.int64).tolist()

def capture(dtype,layout,method):
    source=[1,2,3,4,5,6]
    x=np.array(source,dtype=np.int64).view(dtype)
    a=pa.array(x);start,stop=0,6
    if layout=="slice":a=a.slice(1,4);start,stop=1,5
    if layout=="chunked-one":a=pa.chunked_array([a])
    if layout=="chunked-two":a=pa.chunked_array([a.slice(0,3),a.slice(3)])
    plan=dict(schema="arrow-owned-plan-v1",dtype=dtype,source=source,start=start,stop=stop,
              source_index=start,source_word=99,snapshot_index=0,snapshot_word=77)
    r=np.array(a,copy=True) if method=="native" else owned_snapshot(a)
    trace=dict(schema="arrow-owned-trace-v1",plan_sha256=hashlib.sha256(encode(plan)).hexdigest(),dtype=str(r.dtype),
               shared_source=bool(np.shares_memory(r,x)),writeable=bool(r.flags.writeable),
               source_before=raw_words(x),snapshot_before=raw_words(r))
    x.view(np.int64)[start]=99
    trace.update(source_after_change=raw_words(x),snapshot_after_change=raw_words(r),
                 write_attempted=bool(r.flags.writeable))
    if r.flags.writeable:r.view(np.int64)[0]=77
    trace.update(source_after_write=raw_words(x),snapshot_after_write=raw_words(r) if r.flags.writeable else None)
    return plan,trace

def run():
    out={}
    for dtype,layout in (("datetime64[ns]","full"),("timedelta64[ms]","slice"),("int64","chunked-one"),
                         ("datetime64[s]","chunked-two"),("int64","full")):
        p,n=capture(dtype,layout,"native");pp,o=capture(dtype,layout,"owned")
        assert p==pp
        out[dtype+"/"+layout]={"plan":p,"native":n,"owned":o}
    return out
if __name__=="__main__":sys.stdout.buffer.write(encode(run()))
