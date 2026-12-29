"""Actual Arrow buffer and validity round-trip, not Python datetime conversion."""
import itertools,json
import numpy as np
import pyarrow as pa
from arrow_snapshot_ownership import owned_snapshot
from arrow_temporal_validity import MIN,needs_validity,temporal_sidecar,restore

def array(typ,words,valid):
    bitmap=sum(int(v)<<i for i,v in enumerate(valid))
    return pa.Array.from_buffers(typ,len(words),[pa.py_buffer(bytes([bitmap])),pa.py_buffer(np.array(words,dtype=np.int64))])
def fixture(typ,words,valid,layout):
    if layout=="whole":return array(typ,words,valid)
    if layout=="slice":return array(typ,[11,*words,12],[True,*valid,True]).slice(1,4)
    return pa.chunked_array([array(typ,words[:2],valid[:2]),array(typ,words[2:],valid[2:])],type=typ)
def replay():
    result={"arrow":pa.__version__,"numpy":np.__version__,"cases":0,"native_validity_loss":0,"owned_validity_loss":0,"sidecar_mismatch":0,"strict_reject":0,"collisions":0}
    for unit,maker,layout in itertools.product(("s","ms","us","ns"),(pa.timestamp,pa.duration),("whole","slice","chunked")):
        typ=maker(unit);projected=[]
        for vals,mask in (
            ([MIN,MIN,MIN+1,7],[True,False,True,True]),
            ([MIN,MIN,MIN+1,7],[False,True,True,True]),
            ([MIN,MIN,MIN+1,7],[True,True,True,True]),
            ([10,MIN,MIN+1,7],[True,False,True,True]),
        ):
            a=fixture(typ,vals,mask,layout)
            # Source identity is checked independently without evaluating extreme datetimes.
            if a.is_valid().to_pylist()!=mask:raise ValueError("source validity mismatch")
            native=a.to_numpy(zero_copy_only=False);own=owned_snapshot(a)
            if not np.array_equal(native.view("int64"),own.view("int64")):raise ValueError("owned projection differs")
            projected.append(own.view("int64").tolist())
            def back(x):return pa.array(x,type=typ).is_valid().to_pylist()
            result["cases"]+=1
            result["native_validity_loss"]+=back(native)!=mask
            result["owned_validity_loss"]+=back(own)!=mask
            result["strict_reject"]+=needs_validity(vals,mask)
            kind,words,valid=temporal_sidecar(a)
            rebuilt=restore(kind,words,valid)
            logical=rebuilt.view(pa.int64()).to_pylist()
            expected=[w if v else None for w,v in zip(vals,mask)]
            result["sidecar_mismatch"]+=not (kind==str(typ) and words.flags.owndata and valid.flags.owndata and words.flags.writeable and valid.flags.writeable and valid.tolist()==mask and logical==expected and rebuilt.type==typ)
        result["collisions"]+=projected[0]==projected[1]==projected[2] and projected[3]!=projected[0]
    values=np.array([MIN,MIN+1,7],dtype=np.int64)
    bitmap=bytearray([5])
    a=pa.Array.from_buffers(pa.timestamp("ns"),3,[pa.py_buffer(bitmap),pa.py_buffer(values)])
    kind,words,valid=temporal_sidecar(a)
    values[0]=17;bitmap[0]=7
    if a.view(pa.int64()).to_pylist()!=[17,MIN+1,7]:raise ValueError("source mutation mismatch")
    if words.tolist()!=[MIN,0,7] or valid.tolist()!=[True,False,True]:raise ValueError("sidecar mutated with source")
    words[0]=19;valid[2]=False
    if a.view(pa.int64()).to_pylist()!=[17,MIN+1,7]:raise ValueError("source mutation mismatch")
    result["mutation_isolation"]=True
    return result
if __name__=="__main__":
    print(json.dumps(replay(),sort_keys=True,indent=2))
