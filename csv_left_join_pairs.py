"""Produce bounded literal CSV row-pair results from two approved source tables."""
import argparse
from bisect import bisect_left, bisect_right
import csv
import io
import sys
from csv_left_join_review import snapshot, project, MAX_BYTES
from left_join_pair_receipt import MAX_ROWS


def produce(left,right,*,left_pin,right_pin,left_id,right_id,keys,null_token,match_nulls,inner=False):
    if (type(left_pin) is not str or type(right_pin) is not str or
        not 1<=len(keys)<=4 or len(keys)!=len(set(keys)) or
        left_id==right_id or left_id in keys or right_id in keys or
        type(null_token) is not str or not null_token or "\0" in null_token or len(null_token)>256 or
        type(match_nulls) is not bool or type(inner) is not bool):
        raise ValueError("explicit approved columns and null policy")
    a,_=snapshot(left,left_pin);b,_=snapshot(right,right_pin)
    def rows(raw, id_column):
        seen=set()
        for ident,*parts in project(raw,[id_column,*keys]):
            if not ident or ident==null_token or len(ident)>256 or ident in seen:
                raise ValueError("unique nonempty unreserved ID")
            seen.add(ident)
            # Tagged tuples make null and literal empty strings distinct.
            key=tuple((0,"") if value==null_token else (1,value) for value in parts)
            yield ident,key
    ordered=sorted(((key,ident) for ident,key in rows(b,right_id)
                    if match_nulls or all(tag for tag,_ in key)),key=lambda x:x[0])
    index=[k for k,_ in ordered]
    out=io.StringIO(newline="")
    write=csv.writer(out,lineterminator="\r\n").writerow
    write([left_id,right_id])
    count=0
    for ident,key in rows(a,left_id):
        lo,hi=(bisect_left(index,key),bisect_right(index,key)) if match_nulls or all(tag for tag,_ in key) else (0,0)
        add=(hi-lo) or int(not inner)
        if count+add>MAX_ROWS:raise ValueError("output pair budget")
        if hi>lo:
            for j in range(lo,hi):write([ident,ordered[j][1]])
        elif not inner:
            write([ident,null_token])
        count+=add
        if out.tell()>MAX_BYTES:raise ValueError("output byte budget")
    raw=out.getvalue().encode("utf8")
    if len(raw)>MAX_BYTES:raise ValueError("output byte budget")
    return raw


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("left");p.add_argument("right")
    p.add_argument("--left-sha256",required=True);p.add_argument("--right-sha256",required=True)
    p.add_argument("--left-id",default="left_id");p.add_argument("--right-id",default="right_id")
    p.add_argument("--key",action="append",required=True);p.add_argument("--null-token",required=True)
    p.add_argument("--null-policy",choices=("match","never"),required=True)
    p.add_argument("--inner",action="store_true")
    a=p.parse_args()
    try:
        raw=produce(a.left,a.right,left_pin=a.left_sha256,right_pin=a.right_sha256,left_id=a.left_id,right_id=a.right_id,
                    keys=a.key,null_token=a.null_token,match_nulls=a.null_policy=="match",inner=a.inner)
    except (ValueError,OSError,TypeError,csv.Error,UnicodeError,RecursionError):
        p.exit(2,"CSV join producer unavailable\n")
    sys.stdout.buffer.write(raw);return 0


if __name__=="__main__":raise SystemExit(main())
