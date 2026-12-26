"""Real Python and Node JSON round-trips for a signed-zero direction contract."""
import json
import math
import subprocess
from json_decimal_receipt import compare

SOURCE='''[{"key":"integer-negative","value":-0},{"key":"fraction-negative","value":-0.0},
{"key":"exponent-negative","value":-0e5},{"key":"integer-positive","value":0},
{"key":"fraction-positive","value":0.0},{"key":"exponent-positive","value":0e5},
{"key":"underflow-negative","value":-1e-400},{"key":"ordinary","value":1.25}]'''


def angles(values):
    return [int(math.copysign(1, math.atan2(v, -1.0))) for v in values]


def replay():
    python=json.loads(SOURCE)
    python_output=json.dumps(python)
    js='''const x=JSON.parse(process.argv[1]);
const angles=rows=>rows.map(r=>Math.sign(Math.atan2(r.value,-1)));
const out=JSON.stringify(x);const y=JSON.parse(out);
process.stdout.write(JSON.stringify({output:out,before:angles(x),after:angles(y)}));'''
    node=json.loads(subprocess.check_output(["node","-e",js,SOURCE],text=True,timeout=20))
    result=[]
    for name,out,before,after in (
        ("python",python_output,angles([r["value"] for r in python]),
         angles([r["value"] for r in json.loads(python_output)])),
        ("node",node["output"],node["before"],node["after"])):
        ordinary=compare(SOURCE,out,"key",["value"])
        strict=compare(SOURCE,out,"key",["value"],preserve_signed_zero=True)
        result.append({"runtime":name,"before_direction_sign":before,"after_direction_sign":after,
                       "ordinary_changes":ordinary["changes"],"signed_zero_changes":strict["changes"]})
    return {"node":subprocess.check_output(["node","--version"],text=True).strip(),
            "results":result}


if __name__=="__main__":print(json.dumps(replay(),indent=2))
