"""Read real xarray results on synthetic arrays and capture approved controls."""
import itertools
import json
from pathlib import Path
import sys
import numpy as np
import xarray as xr
from extreme_coordinate_receipt import expected, matches
from extreme_coordinate_xarray import locate, scalar


def cases():
    for transpose,missing,duplicate,mode in itertools.product((False,True),("none","partial","all"),(False,True),("min","max")):
        values=np.array([[3.,1.,8.],[8.,1.,4.]])
        if missing=="partial":
            values[0,1]=np.nan
            values[1,0]=np.nan
        if missing=="all": values[:]=np.nan
        da=xr.DataArray(values,dims=["row","col"],coords={"row":["北","北" if duplicate else "南"],"col":[30,10,20]})
        if transpose: da=da.transpose("col","row")
        yield f"{int(transpose)}-{missing}-{int(duplicate)}-{mode}",da,mode
    for mode,values in (
        ("min",[[np.nan,np.inf]]),("max",[[np.nan,-np.inf]]),
        ("min",[[2**63-1,2**63-2]]),("max",[[2**63-2,2**63-1]]),
        ("min",[[1.,1.]]),("max",[[1.,1.]])
    ):
        yield f"boundary-{mode}-{len(str(values))}-{str(values[0][0])}",xr.DataArray(values,dims=["row","col"],coords={"row":["北"],"col":[30,10]}),mode


def main(path):
    plan, delivered, labels_only = {},{},{}
    for key,da,mode in cases():
        plan[key]={"mode":mode,"dimensions":[{"name":d,"labels":[scalar(v) for v in da.coords[d].values]} for d in da.dims],
                   "values":[None if da.dtype.kind=="f" and np.isnan(v) else scalar(v) for v in da.values.ravel(order="C")]}
        delivered[key]=locate(da,mode)
        try:
            r=getattr(da,"idx"+mode)(...,skipna=True)
            labels_only[key]={d:None if isinstance(x.item(),float) and np.isnan(x.item()) else scalar(x.item()) for d,x in r.items()}
        except Exception as e: labels_only[key]={"error":type(e).__name__}
    wrong=0
    for k,c in plan.items():
        native=labels_only[k]
        if "error" in native: continue
        ref=expected(c)
        expected_labels={d["dimension"]:d["label"] for d in ref["coordinates"]} if ref is not None else {d["name"]:None for d in c["dimensions"]}
        wrong+=native!=expected_labels
    summary={"version":xr.__version__,"cases":len(plan),"accepted":sum(matches(expected(c),delivered[k]) for k,c in plan.items()),
             "native_label_errors":sum("error" in x for x in labels_only.values()),"native_wrong_labels":wrong}
    out={"summary":summary,"plan":plan,"delivered":delivered,"native_labels":labels_only}
    Path(path).write_text(json.dumps(out,ensure_ascii=True,sort_keys=True,indent=2,allow_nan=False)+"\n",encoding="utf-8")
    print(json.dumps(summary,sort_keys=True))


if __name__=="__main__":
    main(sys.argv[1])
