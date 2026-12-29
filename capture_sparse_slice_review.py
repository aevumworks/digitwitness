"""Observe native pandas output for a small, explicitly synthetic plan."""
import argparse,json
from sparse_slice_replay import make
from sparse_slice_review import read,decode,sha,record,roster,fields,signed

def capture(raw):
    rows=[]
    plan=decode(raw)
    fields(plan,("schema","cases"))
    if plan["schema"]!="sparse-slice-plan-v1":raise ValueError("unsupported plan")
    for case in roster(plan["cases"]).values():
        fields(case,("id","source","slice"))
        s=record(case["source"])
        if s["length"]>100000:raise ValueError("native demonstration length budget")
        slc=case["slice"]
        if type(slc) is not list or len(slc)!=3:raise ValueError("invalid slice")
        for x in slc:
            if x is not None:signed(x)
        a=make(s["length"],s["positions"],s["values"],s["kind"],s["fill"])
        b=a[slice(*case["slice"])]
        rows.append({"id":case["id"],"result":{"length":len(b),"positions":b.sp_index.to_int_index().indices.tolist(),"values":b.sp_values.tolist(),"fill":int(b.fill_value),"kind":b.kind,"dtype":str(b.dtype.subtype)}})
    return {"schema":"sparse-slice-capture-v1","plan_sha256":sha(raw),"cases":rows}
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("plan");a=p.parse_args()
    print(json.dumps(capture(read(a.plan)),sort_keys=True,indent=2))
