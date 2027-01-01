"""Ordinary generated netCDF files; native writer and independent raw reader."""
import json,tempfile,sys,warnings
from pathlib import Path
import numpy as np
import xarray as xr
import netCDF4 as nc
from unsigned_delivery_receipt import review

def replay(example=False):
    rows=[]; first=None
    with tempfile.TemporaryDirectory() as t:
      for bits in (8,16,32):
       half=1<<(bits-1)
       for dtype,marker,raw in [(f"int{bits}","true",[-1,-2,0,1,half-1,-half]),(f"uint{bits}","false",[2*half-1,2*half-2,0,1,half-1,half])]:
        for location in ("attrs","encoding"):
         for missing in ("none","fill","missing"):
            a=xr.DataArray(np.array(raw,dtype=dtype),dims="x",name="v")
            getattr(a,location)["_Unsigned"]=marker
            if missing!="none": a.encoding["_FillValue" if missing=="fill" else "missing_value"]=3
            p=Path(t)/"output.nc"
            with warnings.catch_warnings(record=True) as w:
                a.to_netcdf(p,engine="netcdf4")
                # Separate netCDF4 raw reader: no automatic mask/scale.
                with nc.Dataset(p) as df:
                    v=df.variables["v"];v.set_auto_maskandscale(False)
                    obs={"dtype":str(v.dtype),"marker":getattr(v,"_Unsigned",None),"raw":v[:].tolist()}
                with xr.open_dataset(p,engine="netcdf4") as d:
                    vals=d.v.values.tolist()
                    assert all(np.isfinite(v) and v==int(v) for v in vals)
                    obs["decoded"]=[int(v) for v in vals]
            inp={"dtype":dtype,"raw":raw,"marker":marker,"observed":obs}; r=review(**inp)
            rows.append({"dtype":dtype,"marker":marker,"location":location,"missing":missing,"issues":r["issues"],"warnings":len(w)})
            if first is None and not r["matches"]:first=inp
    return first if example else {"xarray":xr.__version__,"netCDF4":nc.__version__,"rows":rows}
if __name__=="__main__":print(json.dumps(replay("--example" in sys.argv),indent=2))
