"""Verify actual one-dimensional NPY int64/float64 membership and bool mask."""
import argparse
import ast
import json
from pathlib import Path
import struct

from mixed_membership_receipt import exact_membership_keys,sha,read,MAX_ITEMS

MAGIC=b"\x93NUMPY"
MAX_HEADER=4096


def _array_view(data,kind):
    if kind not in ("integer","float","mask"):
        raise ValueError("unsupported array role")
    if data[:6]!=MAGIC or data[6:8] not in (b"\x01\x00",b"\x02\x00"):
        raise ValueError("NPY v1/v2 required")
    fmt="<H" if data[6]==1 else "<I"
    offset=8+struct.calcsize(fmt)
    if len(data)<offset:
        raise ValueError("missing header length")
    n=struct.unpack_from(fmt,data,8)[0]
    end=offset+n
    if not 0<n<=MAX_HEADER or end>len(data) or data[end-1:end]!=b"\n" or end%16:
        raise ValueError("NPY header extent")
    tree=ast.parse(data[offset:end].decode("ascii").strip(),mode="eval").body
    if not isinstance(tree,ast.Dict) or len(tree.keys)!=3:
        raise ValueError("NPY header schema")
    keys=[ast.literal_eval(k) for k in tree.keys]
    if not all(type(k) is str for k in keys) or set(keys)!={"descr","fortran_order","shape"}:
        raise ValueError("NPY header keys")
    header=ast.literal_eval(tree)
    shape=header["shape"];descr=header["descr"]
    if (type(shape) is not tuple or len(shape)!=1 or type(shape[0]) is not int
            or not 0<=shape[0]<=MAX_ITEMS or type(header["fortran_order"]) is not bool
            or type(descr) is not str):
        raise ValueError("bounded one-dimensional primitive array required")
    wanted={"integer":("<i8",">i8"),"float":("<f8",">f8"),"mask":("|b1",)}[kind]
    if descr not in wanted:
        raise ValueError("array dtype mismatch")
    size=1 if kind=="mask" else 8
    if len(data)-end!=shape[0]*size:
        raise ValueError("NPY payload extent")
    payload=memoryview(data)[end:]
    if kind=="mask":
        if any(i not in (0,1) for i in payload):
            raise ValueError("noncanonical boolean byte")
        return shape[0],payload,None
    code=descr[0]+("q" if kind=="integer" else "d")
    return shape[0],payload,code


def array(data,kind):
    _,payload,code=_array_view(data,kind)
    if code is None:
        return [bool(i) for i in payload]
    return [v[0] for v in struct.iter_unpack(code,payload)]


def review(integers,floats,mask,integer_pin,float_pin):
    if sha(integers)!=integer_pin or sha(floats)!=float_pin:
        raise ValueError("approved NPY source digest mismatch")
    n,a,acode=_array_view(integers,"integer")
    k,b,bcode=_array_view(floats,"float")
    m,actual,_=_array_view(mask,"mask")
    if m!=n:
        raise ValueError("mask length")
    keys=exact_membership_keys(v[0] for v in struct.iter_unpack(bcode,b))
    expected_count=observed_count=0
    false_positive=[];false_negative=[]
    for i,((value,),flag) in enumerate(zip(struct.iter_unpack(acode,a),actual)):
        expected=value in keys
        observed=bool(flag)
        expected_count+=expected
        observed_count+=observed
        if observed and not expected:false_positive.append(i)
        elif expected and not observed:false_negative.append(i)
    return {"matched":not(false_positive or false_negative),"integer_sha256":integer_pin,"float_sha256":float_pin,
            "mask_sha256":sha(mask),"rows":n,"lookup_rows":k,
            "expected_matches":expected_count,"observed_matches":observed_count,
            "false_positive_ordinals":false_positive,"false_negative_ordinals":false_negative}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("integers",type=Path);p.add_argument("floats",type=Path);p.add_argument("mask",type=Path)
    p.add_argument("--require-integers-sha256",required=True);p.add_argument("--require-floats-sha256",required=True)
    a=p.parse_args()
    try:
        r=review(read(a.integers),read(a.floats),read(a.mask),a.require_integers_sha256,a.require_floats_sha256)
    except (ValueError,OSError,TypeError,OverflowError,RecursionError,SyntaxError,struct.error):
        p.exit(2,"NPY membership evidence unavailable\n")
    print(json.dumps(r,sort_keys=True))
    return int(not r["matched"])


if __name__=="__main__":
    raise SystemExit(main())
