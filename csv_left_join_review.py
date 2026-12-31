"""Read-only CSV pair receipt from two approved literal-text source tables."""
import argparse,csv,hashlib,io,json,re
from pathlib import Path
from left_join_pair_receipt import review,MAX_ROWS
MAX_BYTES=8*1024*1024

def snapshot(path,pin=None):
    with Path(path).open("rb") as f: raw=f.read(MAX_BYTES+1)
    if len(raw)>MAX_BYTES:raise ValueError("CSV byte budget")
    digest=hashlib.sha256(raw).hexdigest()
    if pin is not None and (not re.fullmatch(r"[0-9a-f]{64}",pin) or pin!=digest):
        raise ValueError("approved source CSV pin mismatch")
    return raw,digest

def project(raw,columns):
    reader=csv.reader(io.StringIO(raw.decode("utf-8-sig"),newline=""),strict=True)
    header=next(reader,None)
    if not header or len(header)>128 or len(set(header))!=len(header) or any(not x or "\0" in x for x in header):
        raise ValueError("ambiguous or invalid CSV header")
    if not columns or len(set(columns))!=len(columns) or not set(columns)<=set(header):
        raise ValueError("explicit distinct existing columns required")
    indices=[header.index(c) for c in columns]
    output=[]
    for row in reader:
        if len(row)!=len(header) or len(output)>=MAX_ROWS:raise ValueError("CSV row shape or count")
        values=[row[i] for i in indices]
        if any("\0" in v or len(v)>32768 for v in values):raise ValueError("bounded literal text fields")
        output.append(values)
    return output

def compare(left,right,observed,*,left_pin,right_pin,left_id,right_id,keys,null_token,match_nulls,inner=False):
    if not 1<=len(keys)<=4 or type(null_token) is not str or not null_token or "\0" in null_token or len(null_token)>256:
        raise ValueError("explicit keys and nonempty reserved null token")
    if left_id==right_id or left_id in keys or right_id in keys:
        raise ValueError("distinct ID and key columns")
    if type(left_pin) is not str or type(right_pin) is not str:raise ValueError("both approved source digests required")
    a,ap=snapshot(left,left_pin);b,bp=snapshot(right,right_pin);c,cp=snapshot(observed)
    def convert(rows):
        out=[]
        for id,*key in rows:
            if not id or id==null_token or len(id)>256:raise ValueError("invalid or reserved source ID")
            out.append({"id":id,"key":[None if cell==null_token else cell for cell in key]})
        return out
    lhs=convert(project(a,[left_id,*keys]));rhs=convert(project(b,[right_id,*keys]))
    pairs=[]
    for l,r in project(c,[left_id,right_id]):
        if not l or l==null_token or not r or len(l)>256 or len(r)>256:raise ValueError("invalid output ID")
        pairs.append([l,None if r==null_token else r])
    result=review(lhs,rhs,match_nulls,pairs,inner=inner)
    return {**result,"left_sha256":ap,"right_sha256":bp,"observed_sha256":cp,
            "nulls_match":match_nulls,"inner":inner}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("left");p.add_argument("right");p.add_argument("observed")
    p.add_argument("--left-sha256",required=True);p.add_argument("--right-sha256",required=True)
    p.add_argument("--left-id",default="left_id");p.add_argument("--right-id",default="right_id")
    p.add_argument("--key",action="append",required=True);p.add_argument("--null-token",required=True)
    p.add_argument("--null-policy",choices=("match","never"),required=True)
    p.add_argument("--inner",action="store_true")
    a=p.parse_args()
    try:r=compare(a.left,a.right,a.observed,left_pin=a.left_sha256,right_pin=a.right_sha256,left_id=a.left_id,right_id=a.right_id,keys=a.key,null_token=a.null_token,match_nulls=a.null_policy=="match",inner=a.inner)
    except (ValueError,OSError,TypeError,csv.Error,UnicodeError,RecursionError):p.exit(2,"CSV join evidence unavailable\n")
    print(json.dumps(r,sort_keys=True))
    return 0 if r["accepted"] else 1
if __name__=="__main__":raise SystemExit(main())
