"""Dependency-free, source-pinned outer addition of two nullable integer CSV files."""
import argparse,csv,hashlib,io,json,os,re,tempfile
from pathlib import Path

LIMIT=16*1024*1024
INTEGER=re.compile(r"(?:0|-?[1-9][0-9]*)\Z")

def sha(raw):return hashlib.sha256(raw).hexdigest()

def bounded(path,limit=LIMIT):
    with Path(path).open("rb") as f:raw=f.read(limit+1)
    if len(raw)>limit:raise ValueError("input byte budget exceeded")
    return raw

def unique(pairs):
    out={}
    for k,v in pairs:
        if k in out:raise ValueError("duplicate plan key")
        out[k]=v
    return out

def bounds(dtype):
    if dtype=="Int64":return -(1<<63),(1<<63)-1
    if dtype=="UInt64":return 0,(1<<64)-1
    raise ValueError("explicit Int64 or UInt64 required")

def parse(raw,key,dtype):
    low,high=bounds(dtype)
    text=raw.decode("utf-8",errors="strict")
    rd=csv.reader(io.StringIO(text,newline=""),strict=True)
    try: header=next(rd)
    except StopIteration:raise ValueError("missing CSV header")
    if (not header or header[0]!=key or len(header)<2 or any(not x for x in header)
        or len(set(header))!=len(header) or len(header)>1001):
        raise ValueError("first column must be the explicit unique row key")
    result={}
    for row in rd:
        if len(row)!=len(header) or not row[0] or row[0] in result:
            raise ValueError("missing/duplicate row key or inconsistent width")
        if (len(result)+1)*(len(header)-1)>100000:raise ValueError("input cell budget exceeded")
        cells={}
        for c,v in zip(header[1:],row[1:]):
            if v=="":
                cells[c]=None
                continue
            if len(v)>21 or not INTEGER.fullmatch(v):raise ValueError("noncanonical integer cell")
            n=int(v)
            if not low<=n<=high:raise OverflowError("input outside dtype")
            cells[c]=n
        result[row[0]]=cells
    return header[1:],result

def prepare(left,right,plan,plan_sha):
    p_raw=bounded(plan,64*1024)
    if sha(p_raw)!=plan_sha:raise ValueError("approved plan digest mismatch")
    p=json.loads(p_raw,object_pairs_hook=unique)
    if (type(p) is not dict or set(p)!={"version","key","dtype","left_sha256","right_sha256"}
        or type(p["version"]) is not int or p["version"]!=1 or type(p["key"]) is not str or not p["key"]):
        raise ValueError("invalid explicit plan")
    a_raw,b_raw=bounded(left),bounded(right)
    if sha(a_raw)!=p["left_sha256"] or sha(b_raw)!=p["right_sha256"]:raise ValueError("source digest mismatch")
    ac,a=parse(a_raw,p["key"],p["dtype"]);bc,b=parse(b_raw,p["key"],p["dtype"])
    rows=sorted(set(a)|set(b));cols=sorted(set(ac)|set(bc))
    if not rows or len(rows)*len(cols)>100000:raise ValueError("empty or excessive cell roster")
    low,high=bounds(p["dtype"])
    stream=io.StringIO(newline="")
    w=csv.writer(stream,lineterminator="\n")
    w.writerow([p["key"],*cols])
    for r in rows:
        record=[r]
        for c in cols:
            x,y=a.get(r,{}).get(c),b.get(r,{}).get(c)
            if x is None and y is None:record.append("");continue
            v=(x or 0)+(y or 0)
            if not low<=v<=high:raise OverflowError("sum outside dtype")
            record.append(str(v))
        w.writerow(record)
    result=stream.getvalue().encode("utf-8")
    # Independent numeric receipt checks parsed outgoing values and complete row/column identity.
    oc,observed=parse(result,p["key"],p["dtype"])
    from nullable_add_receipt import audit
    # Include explicitly declared all-null cells and rows in the input maps.
    for source,declared in ((a,ac),(b,bc)):
        for row in source.values():
            for c in declared:row.setdefault(c,None)
    actual=[dict(row=r,column=c,dtype=p["dtype"],value=None if v is None else str(v))
            for r,cells in observed.items() for c,v in cells.items()]
    # A header-only source can contribute columns even if it has no rows; reject
    # such sources rather than guessing a roster the independent receipt lacks.
    if not a or not b or oc!=cols or audit(a,b,actual,p["dtype"]):raise ValueError("output receipt failed")
    return result

def publish(path,data):
    path=Path(path)
    fd,name=tempfile.mkstemp(prefix=".nullable-add-",dir=path.parent)
    try:
        with os.fdopen(fd,"wb") as f:
            f.write(data);f.flush();os.fsync(f.fileno())
        if Path(name).read_bytes()!=data:raise ValueError("staged bytes differ")
        os.link(name,path)
    finally:Path(name).unlink()

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ("left","right","plan","output"):p.add_argument(name,type=Path)
    p.add_argument("--sha256",required=True);a=p.parse_args()
    try:
        data=prepare(a.left,a.right,a.plan,a.sha256)
        publish(a.output,data)
    except (ValueError,TypeError,KeyError,OverflowError,OSError,csv.Error) as e:
        print(json.dumps({"accepted":False,"error":str(e)}));return 2
    print(json.dumps({"accepted":True,"sha256":sha(data)}));return 0
if __name__=="__main__":raise SystemExit(main())
