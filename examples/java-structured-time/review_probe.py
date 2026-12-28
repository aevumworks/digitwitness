"""Verify actual native probe against independent limited schema-format policy."""
import json
import re
import sys
from datetime import date,datetime,time
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from time_projection_receipt import review

def shape(schema,value):
    typ=schema["type"]
    if typ=="object":
        if type(value) is not dict or set(value)!=set(schema["required"]):return False
        return all(shape(schema["properties"][k],v) for k,v in value.items())
    if typ=="integer":return type(value) is int
    if typ!="string" or type(value) is not str:return False
    f=schema.get("format")
    if f is None:return True
    try:
        if f=="date":return re.fullmatch(r"\d{4}-\d{2}-\d{2}",value) is not None and bool(date.fromisoformat(value))
        if f=="date-time":
            return re.fullmatch(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:Z|[+-]\d{2}:\d{2})",value) is not None and datetime.fromisoformat(value).tzinfo is not None
        if f=="time":return re.fullmatch(r"\d{2}:\d{2}:\d{2}(?:Z|[+-]\d{2}:\d{2})",value) is not None and time.fromisoformat(value).tzinfo is not None
    except ValueError:return False
    raise ValueError("unsupported fixture format")

def check(raw):
    assert raw["sdk"]=="5.12.0" and raw["model_called"] is False and raw["sdk_jar_sha256"]=="aa2d2dd3d653553f4426b188ba13519e4c76b7b1f0e3374a591a3ce5a2363e00"
    out=[];mismatch=0;projection=[]
    for t in raw["types"]:
        cases=[]
        for c in t["cases"]:
            expected=shape(t["schema"]["properties"]["value"],c["input"])
            mismatch+=expected!=c["parsed"]
            cases.append({"input":c["input"],"schema_subset_accepts":expected,"sdk_parsed":c["parsed"],"value":c["value"]})
            if t["type"] in ("OffsetDateTime","ZonedDateTime","Instant") and c["parsed"]:
                src=c["input"];mode="zone_identity" if "[" in src else "wall_offset"
                for selected in ("instant",mode):
                    x=review({"schema":"digitwitness.time-projection.v1","source":src,"policy":selected},{"value":c["value"]})
                    projection.append({"type":t["type"],"input":src,"policy":selected,**x})
        out.append({"type":t["type"],"property_schema":t["schema"]["properties"]["value"],"cases":cases})
    return {"sdk":raw["sdk"],"sdk_jar_sha256":raw["sdk_jar_sha256"],"model_called":False,"cases":sum(len(x["cases"]) for x in out),
            "parse_schema_disagreements":mismatch,"types":out,"projection":projection}
if __name__=="__main__":
    x=json.loads(Path(sys.argv[1]).read_text());print(json.dumps(check(x),indent=2,sort_keys=True))
