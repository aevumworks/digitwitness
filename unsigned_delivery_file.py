"""Read two local netCDF files and verify one ordinary integer variable."""
import argparse,json
from pathlib import Path
import math
from unsigned_delivery_receipt import review

def inventory(path,variable):
    import netCDF4 as nc
    import xarray as xr
    # No write mode and no globbing or external datasets.
    with nc.Dataset(path,"r") as ds:
        if variable not in ds.variables:raise ValueError("variable not present")
        v=ds.variables[variable]
        dtype=str(v.dtype)
        if dtype not in ("int8","uint8","int16","uint16","int32","uint32"):
            raise ValueError("unsupported integer storage")
        if not 1<=math.prod(v.shape)<=100000:raise ValueError("variable size outside receipt bound")
        shape=list(v.shape); dims=list(v.dimensions); marker=getattr(v,"_Unsigned",None)
        if any(a in v.ncattrs() for a in ("scale_factor","add_offset")):
            raise ValueError("scaled variables are not supported")
        v.set_auto_maskandscale(False)
        raw=v[:].reshape(-1).tolist()
    with xr.open_dataset(path,engine="netcdf4",decode_times=False,decode_timedelta=False) as ds:
        v=ds[variable]
        if list(v.shape)!=shape or list(v.dims)!=dims:raise ValueError("decoded shape or dimensions differ")
        vals=v.values.reshape(-1).tolist()
        if any(not isinstance(x,(int,float)) or not math.isfinite(x) or int(x)!=x for x in vals):
            raise ValueError("masked, noninteger or nonfinite decoded values unsupported")
        decoded=[int(x) for x in vals]
    return {"dtype":dtype,"raw":raw,"marker":marker,"decoded":decoded,"shape":shape,"dimensions":dims}

def compare(source,delivered,variable):
    a=inventory(source,variable);b=inventory(delivered,variable)
    r=review(a["dtype"],a["raw"],a["marker"],b)
    if a["decoded"]!=r["expected_decoded"]:raise ValueError("source does not satisfy declared integer interpretation")
    issues=r["issues"]
    if a["shape"]!=b["shape"]:issues.append("shape")
    if a["dimensions"]!=b["dimensions"]:issues.append("dimension_order")
    return {"matches":not issues,"issues":issues,"source_count":len(a["raw"]),"delivered_count":len(b["raw"])}

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("source",type=Path);p.add_argument("delivered",type=Path);p.add_argument("--variable",required=True);a=p.parse_args()
    try:
        if not a.source.is_file() or not a.delivered.is_file():raise ValueError("two existing local files required")
        r=compare(a.source,a.delivered,a.variable);print(json.dumps(r,indent=2));return int(not r["matches"])
    except (ValueError,TypeError,KeyError,OSError,ImportError,RuntimeError) as e:
        print(json.dumps({"error":str(e)}));return 2
if __name__=="__main__":raise SystemExit(main())
