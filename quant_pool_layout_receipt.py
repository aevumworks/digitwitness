"""Verify equal-quantization uint8 global spatial averages and axis order."""
import argparse,json,math
from fractions import Fraction
from pathlib import Path

def expected(shape,values,layout):
    if layout not in ("NCHW","NHWC") or not isinstance(shape,list) or len(shape)!=4 or any(type(x) is not int or x<1 for x in shape):
        raise ValueError("positive four-dimensional NCHW/NHWC shape required")
    if math.prod(shape)>100000 or not isinstance(values,list) or len(values)!=math.prod(shape) or any(type(v) is not int or not 0<=v<=255 for v in values):
        raise ValueError("bounded uint8 source required")
    if layout=="NCHW":n,c,h,w=shape
    else:n,h,w,c=shape
    result=[]
    for batch in range(n):
        for ch in range(c):
            if layout=="NCHW":
                start=(batch*c+ch)*h*w
                total=sum(values[start:start+h*w])
            else:
                start=batch*h*w*c+ch
                total=sum(values[start:start+h*w*c:c])
            result.append(round(Fraction(total,h*w)))
    return ([n,c,1,1] if layout=="NCHW" else [n,1,1,c]),result

def review(shape,values,layout,observed_shape,observed_values):
    want_shape,want=expected(shape,values,layout)
    if not isinstance(observed_shape,list) or any(type(v) is not int or v<1 for v in observed_shape) or not isinstance(observed_values,list) or math.prod(observed_shape)!=len(observed_values) or any(type(v) is not int or not 0<=v<=255 for v in observed_values):
        raise ValueError("bounded uint8 output roster required")
    return {"matches":want_shape==observed_shape and want==observed_values,
            "shape_matches":want_shape==observed_shape,"values_match":want==observed_values,
            "expected_shape":want_shape,"expected_values":want}

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("input",type=Path);a=p.parse_args()
    try:
        d=json.loads(a.input.read_text(encoding="utf8"))
        if not isinstance(d,dict):raise ValueError("object required")
        r=review(**d);print(json.dumps(r,indent=2));return int(not r["matches"])
    except (OSError,ValueError,TypeError,KeyError) as e:print(json.dumps({"error":str(e)}));return 2
if __name__=="__main__":raise SystemExit(main())
