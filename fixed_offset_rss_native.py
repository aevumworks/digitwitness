"""Linux process RSS and exact-value stress, one mode per fresh process."""
import argparse,datetime as dt,gc,hashlib,json,resource,struct,sys,time
from pathlib import Path
import numpy as np
import pyarrow as pa
from fixed_offset_conversion import convert,iter_fixed_offset
N=250_000
ROUNDS=4
ZONE=dt.timezone(dt.timedelta(hours=1))
EPOCH=dt.datetime(1970,1,1,tzinfo=dt.timezone.utc)
def rss():
    line=next(x for x in Path("/proc/self/status").read_text().splitlines() if x.startswith("VmRSS:"))
    return int(line.split()[1])
def peak():return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
def run(mode):
    raw=np.arange(-N//2,N//2,dtype=np.int64)
    a=pa.array(raw,type=pa.timestamp("us",tz="+01:00"))
    tiny=a.slice(0,1000)
    if mode=="native":tiny.to_pylist()
    elif mode=="list":convert(tiny,4096)
    else:
        for _ in iter_fixed_offset(tiny,4096):pass
    gc.collect();before=rss();before_peak=peak();before_blocks=sys.getallocatedblocks()
    h=hashlib.sha256();seen=0;start=time.perf_counter()
    for _ in range(ROUNDS):
        values=a.to_pylist() if mode=="native" else convert(a,4096) if mode=="list" else iter_fixed_offset(a,4096)
        for v in values:
            if v.utcoffset()!=ZONE.utcoffset(None):raise ValueError("offset")
            delta=v-EPOCH
            ticks=(delta.days*86400+delta.seconds)*1_000_000+delta.microseconds
            h.update(struct.pack(">q",ticks));seen+=1
        del values,v
    gc.collect();end=rss();end_peak=peak();elapsed=time.perf_counter()-start
    blocks=sys.getallocatedblocks()-before_blocks
    expected=hashlib.sha256()
    for _ in range(ROUNDS):
        for tick in range(-N//2,N//2):expected.update(struct.pack(">q",tick))
    assert seen==N*ROUNDS and h.digest()==expected.digest()
    return {"arrow":pa.__version__,"mode":mode,"values":seen,"sha256":h.hexdigest(),
            "rss_before_kib":before,"rss_after_kib":end,"peak_before_kib":before_peak,
            "peak_after_kib":end_peak,"allocated_blocks_delta":blocks,"elapsed_seconds":elapsed}
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("mode",choices=["native","list","stream"]);a=p.parse_args()
    print(json.dumps(run(a.mode),sort_keys=True))
