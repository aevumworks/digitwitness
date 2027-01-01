"""Real file-level delivery checks with invented values only."""
import json,tempfile,hashlib,subprocess,sys
from pathlib import Path
import netCDF4 as nc
import numpy as np
import xarray as xr
from unsigned_delivery_file import compare
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(path,dtype,raw,marker,where,fill=False,dim="x"):
    a=xr.DataArray(np.array(raw,dtype=dtype),dims=dim,name="v")
    if marker is not None:getattr(a,where)["_Unsigned"]=marker
    if fill:a.encoding["_FillValue"]=3
    a.to_netcdf(path,engine="netcdf4")
def replay():
    rows=[]
    with tempfile.TemporaryDirectory() as t:
      p=Path(t)/"source.nc";q=Path(t)/"delivered.nc"
      for dtype,marker,raw in [("int16","true",[-1,0,2,-32768]),("uint16","false",[65535,0,2,32768])]:
        write(p,dtype,raw,marker,"attrs")
        for name,where,m,values,fill,dim in [
          ("preserved","attrs",marker,raw,False,"x"),
          ("lost","encoding",marker,raw,False,"x"),
          ("preserved-with-unused-fill","encoding",marker,raw,True,"x"),
          ("wrong-word","attrs",marker,raw[::-1],False,"x"),
          ("different-dimension","attrs",marker,raw,False,"other"),
          ("different-marker","attrs",None,raw,False,"x")]:
            write(q,dtype,values,m,where,fill,dim);before=(sha(p),sha(q))
            r=compare(p,q,"v")
            cli=subprocess.run([sys.executable,"-B",str(Path(__file__).with_name("unsigned_delivery_file.py")),str(p),str(q),"--variable","v"],capture_output=True,text=True,check=False)
            assert cli.returncode==int(not r["matches"]) and json.loads(cli.stdout)==r
            assert before==(sha(p),sha(q))
            rows.append({"dtype":dtype,"case":name,**r})
    return {"xarray":xr.__version__,"netCDF4":nc.__version__,"rows":rows}
if __name__=="__main__":print(json.dumps(replay(),indent=2))
