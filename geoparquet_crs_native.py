"""Actual fictional WKB Parquet transport through generic Arrow/pandas tables."""
import copy
import json
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
from geoparquet_crs_receipt import compare, sha_file

CRS84 = {
    "type":"GeographicCRS","name":"WGS 84 longitude-latitude",
    "datum":{"type":"GeodeticReferenceFrame","name":"World Geodetic System 1984",
             "ellipsoid":{"name":"WGS 84","semi_major_axis":6378137,"inverse_flattening":298.257223563}},
    "coordinate_system":{"subtype":"ellipsoidal","axis":[
        {"name":"Geodetic longitude","abbreviation":"Lon","direction":"east","unit":"degree"},
        {"name":"Geodetic latitude","abbreviation":"Lat","direction":"north","unit":"degree"}]},
    "id":{"authority":"OGC","code":"CRS84"}
}


def point(x,y):
    return struct.pack("<BIdd",1,1,x,y)


def replay():
    import pyarrow as pa
    import pyarrow.parquet as pq
    import pandas as pd
    cases=[]
    with tempfile.TemporaryDirectory() as d:
        a,b=Path(d)/"approved.parquet",Path(d)/"delivered.parquet"
        for count in (1,2):
            for state in ("missing","undefined","explicit"):
                desc={"encoding":"WKB","geometry_types":["Point"]}
                if state!="missing":
                    desc["crs"]=None if state=="undefined" else CRS84
                cols={"geom":desc}
                values={"id":[1,2,3],"geom":[point(1,2),None,point(3,4)]}
                if count==2:
                    cols["other"]={"encoding":"WKB","geometry_types":["Point"],"crs":None}
                    values["other"]=[point(5,6),point(7,8),None]
                doc={"version":"1.1.0","primary_column":"geom","columns":cols}
                source=pa.table(values).replace_schema_metadata({b"geo":json.dumps(doc).encode()})
                pq.write_table(source,a)
                native=pq.read_table(a)
                for method in ("arrow","pandas_default","pandas_schema","remove_crs","set_null","reverse_rows"):
                    if method=="arrow":
                        out=native
                    elif method=="pandas_default":
                        out=pa.Table.from_pandas(native.to_pandas(),preserve_index=False)
                    elif method=="pandas_schema":
                        out=pa.Table.from_pandas(native.to_pandas(types_mapper=pd.ArrowDtype),
                                                schema=native.schema,preserve_index=False)
                    elif method=="reverse_rows":
                        out=native.take(pa.array([2,1,0]))
                    else:
                        other=copy.deepcopy(doc)
                        if method=="remove_crs":
                            other["columns"]["geom"].pop("crs",None)
                        else:
                            other["columns"]["geom"]["crs"]=None
                        out=native.replace_schema_metadata({b"geo":json.dumps(other).encode()})
                    pq.write_table(out,b)
                    result=compare(a,b,sha_file(a))
                    cases.append({"columns":count,"crs":state,"method":method,
                                  "matched":result["matched"],"metadata_matches":result["metadata_matches"],
                                  "geometry_bytes_match":result["geometry_bytes_match"]})
        cli=[]
        for method in ("unchanged","missing_metadata","bad_pin"):
            out=native if method!="missing_metadata" else native.replace_schema_metadata(None)
            pq.write_table(out,b)
            before=(sha_file(a),sha_file(b))
            pin=before[0] if method!="bad_pin" else "0"*64
            result=subprocess.run([sys.executable,"-B","geoparquet_crs_receipt.py",str(a),str(b),
                                   "--require-approved-sha256",pin],capture_output=True)
            cli.append({"method":method,"exit":result.returncode,"unchanged":before==(sha_file(a),sha_file(b))})
    return {"arrow":pa.__version__,"pandas":pd.__version__,"cases":cases,"cli":cli}


if __name__=="__main__":
    print(json.dumps(replay(),indent=2,sort_keys=True))
