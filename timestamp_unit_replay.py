"""Native Arrow and Parquet coercion on artificial signed epoch words."""
import json,tempfile
from pathlib import Path
from timestamp_unit_receipt import analyze

def rows(values):
    return [dict(id=str(i),tick=None if v is None else str(v)) for i,v in enumerate(values)]

def replay():
    import pyarrow as pa
    import pyarrow.parquet as pq
    cases=[]
    with tempfile.TemporaryDirectory() as t:
        for unit,d in (("us",1000),("ms",1000000)):
            values=[-2*d-1,-d-1,-d,-d+1,-1,0,1,d-1,d,d+1,2*d+1,None]
            for zone in (None,"UTC"):
                a=pa.array(values,type=pa.timestamp("ns",zone))
                for route in ("cast","parquet"):
                    divisible=[v for v in values if v is None or v%d==0]
                    aligned=pa.array(divisible,type=pa.timestamp("ns",zone))
                    if route=="cast":control=aligned.cast(pa.timestamp(unit,zone),safe=True)
                    else:
                        path=Path(t)/"aligned.parquet"
                        pq.write_table(pa.table({"t":aligned}),path,coerce_timestamps=unit)
                        control=pq.read_table(path)["t"]
                    exact=analyze(dict(source_unit="ns",target_unit=unit,zone=zone,policy="exact",rows=rows(divisible)),
                                  dict(unit=control.type.unit,zone=control.type.tz,rows=rows(control.cast(pa.int64()).to_pylist())))
                    if not exact["matches"]:raise RuntimeError("strict divisible control mismatch")
                    cases.append(dict(unit=unit,zone=zone,route=route,allow=False,outcome="aligned_control",report=exact))
                    for allow in (False,True):
                        try:
                            if route=="cast":out=a.cast(pa.timestamp(unit,zone),safe=not allow)
                            else:
                                p=Path(t)/"case.parquet"
                                pq.write_table(pa.table({"t":a}),p,coerce_timestamps=unit,allow_truncated_timestamps=allow)
                                out=pq.read_table(p)["t"]
                        except pa.ArrowInvalid:
                            if allow:raise
                            cases.append(dict(unit=unit,zone=zone,route=route,allow=allow,outcome="rejected"))
                            continue
                        if not allow:raise RuntimeError("strict truncation unexpectedly accepted")
                        obs=dict(unit=out.type.unit,zone=out.type.tz,rows=rows(out.cast(pa.int64()).to_pylist()))
                        reports={policy:analyze(dict(source_unit="ns",target_unit=unit,zone=zone,policy=policy,rows=rows(values)),obs) for policy in ("truncate","floor","exact")}
                        if not reports["truncate"]["matches"] or reports["floor"]["matches"] or reports["exact"]["matches"]:
                            raise RuntimeError("native rounding differs from oracle")
                        cases.append(dict(unit=unit,zone=zone,route=route,allow=allow,outcome="converted",reports=reports))
    return dict(arrow=pa.__version__,cases=cases)

if __name__=="__main__":print(json.dumps(replay(),sort_keys=True,indent=2))
