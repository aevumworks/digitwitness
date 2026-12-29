"""Controlled four-word native fixtures; compare restored masks and valid words."""
import argparse,json
import pyarrow as pa
from arrow_snapshot_ownership import owned_snapshot
from arrow_temporal_validity import temporal_sidecar,restore
from arrow_temporal_validity_replay import fixture
from arrow_temporal_review import read,load,sha,fields,roster,valid_record

def capture(raw,route):
    p=load(raw);fields(p,("schema","cases"))
    if p["schema"]!="arrow-temporal-plan-v1":raise ValueError("unsupported plan")
    types={str(t):t for unit in ("s","ms","us","ns") for t in (pa.timestamp(unit),pa.duration(unit))}
    rows=[]
    for c in roster(p["cases"]).values():
        fields(c,("id","layout","source"))
        s=c["source"];words,valid=valid_record(s)
        if len(words)!=4 or c["layout"] not in ("whole","slice","chunked"):raise ValueError("four-word fixture required")
        typ=types[s["type"]];a=fixture(typ,words,valid,c["layout"])
        if route=="owned":
            b=pa.array(owned_snapshot(a),type=typ)
        elif route=="sidecar":
            b=restore(*temporal_sidecar(a))
        else:raise ValueError("unsupported route")
        vals=b.view(pa.int64()).to_pylist()
        rows.append({"id":c["id"],"result":{"type":str(b.type),"words":[str(x) if x is not None else "0" for x in vals],"valid":b.is_valid().to_pylist()}})
    return {"schema":"arrow-temporal-capture-v1","plan_sha256":sha(raw),"cases":rows}
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("plan");p.add_argument("route",choices=("owned","sidecar"));a=p.parse_args()
    print(json.dumps(capture(read(a.plan),a.route),sort_keys=True,indent=2))
