"""Native allocated-block observations in independent CPython processes."""
import argparse,datetime as dt,gc,json,sys
import pyarrow as pa
from fixed_offset_conversion import convert,zone

def correctness():
    count=0
    for name in ("+01:00","-03:30","+00:00","+14:00","-00:30"):
        target=zone(name)
        for unit,factor in (("s",1000000),("ms",1000),("us",1)):
            ticks=[-1234567,-1,0,1,1234567,None]
            a=pa.array(ticks,type=pa.timestamp(unit,tz=name))
            expected=[None if v is None else (dt.datetime(1970,1,1,tzinfo=dt.timezone.utc)+dt.timedelta(microseconds=v*factor)).astimezone(target) for v in ticks]
            for arr in (a,pa.chunked_array([a.slice(0,3),a.slice(3)])):
                old,new=arr.to_pylist(),convert(arr,chunk_size=2)
                def view(values):return [None if v is None else (v.isoformat(),v.fold) for v in values]
                assert view(old)==view(new)==view(expected)
                count+=len(ticks)
    return {"checked_values":count}

def memory(name,mode):
    a=pa.array([0]*1000,type=pa.timestamp("us",tz=name))
    op=(lambda:convert(a)) if mode=="adapter" else a.to_pylist
    op();gc.collect();before=sys.getallocatedblocks()
    for _ in range(30):op()
    gc.collect();growth=sys.getallocatedblocks()-before
    return {"zone":name,"mode":mode,"values":30000,"block_delta":growth,"version":pa.__version__}
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--zone");p.add_argument("--mode",choices=["native","adapter"]);a=p.parse_args()
    print(json.dumps(memory(a.zone,a.mode) if a.zone else correctness(),sort_keys=True))
