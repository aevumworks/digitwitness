"""Stream exact fixed-width column selection receipts from an approved raw mask."""
import argparse,hashlib,json,stat,re,unicodedata
from pathlib import Path

BLOCK=65536
MAX_ROWS=5_000_000
MAX_BYTES=512*1024*1024

def digest(x):
    if type(x) is not str or not re.fullmatch("[0-9a-f]{64}",x):raise ValueError("explicit SHA-256 required")
    return x

def name(x):
    if type(x) is not str or not 1<=len(x.encode("utf-8"))<=200 or x in (".","..") or any(c in x for c in '/\\:\0') or any(ord(c)<32 for c in x):
        raise ValueError("ordinary basename required")
    return x

def parse(plan):
    if type(plan) is not dict or set(plan)!={"rows","mask","columns"}:raise ValueError("approved raw selection plan")
    rows=plan["rows"];mask=plan["mask"];cols=plan["columns"]
    if type(rows) is not int or not 0<=rows<=MAX_ROWS or type(mask) is not dict or set(mask)!={"path","sha256"} or type(cols) is not list or not 1<=len(cols)<=16:
        raise ValueError("bounded roster")
    name(mask["path"]);digest(mask["sha256"])
    folded=lambda n:unicodedata.normalize("NFC",n).casefold()
    sources={folded(mask["path"])};received=set();widths=0
    for c in cols:
        if type(c) is not dict or set(c)!={"source","received","width","sha256"}:raise ValueError("explicit column binding")
        s=folded(name(c["source"]));r=folded(name(c["received"]));digest(c["sha256"])
        w=c["width"]
        if s in sources or r in received or type(w) is not int or not 1<=w<=32:raise ValueError("unique column and width")
        sources.add(s);received.add(r);widths+=w
    if rows*widths>MAX_BYTES:raise ValueError("source byte budget")
    return rows,mask,cols

def linked(s):
    return stat.S_ISLNK(s.st_mode) or bool(getattr(s,"st_file_attributes",0)&getattr(stat,"FILE_ATTRIBUTE_REPARSE_POINT",0))

def ordinary(path):
    s=path.lstat()
    if linked(s) or not stat.S_ISREG(s.st_mode):raise ValueError("regular quiet file required")
    return s

def verify_column(rows,mask,col,source_dir,received_dir):
    width=col["width"];src=source_dir/col["source"];mfile=source_dir/mask["path"];candidate=received_dir/col["received"]
    if ordinary(src).st_size!=rows*width or ordinary(mfile).st_size!=rows:raise ValueError("approved size differs")
    try:
        cs=ordinary(candidate)
        if cs.st_size>MAX_BYTES:raise ValueError("candidate size budget")
        candidate_status="ok"
    except FileNotFoundError:cs=None;candidate_status="missing"
    except (OSError,ValueError):cs=None;candidate_status="unverified"
    from contextlib import ExitStack
    hs=hashlib.sha256();hm=hashlib.sha256();he=hashlib.sha256();ha=hashlib.sha256()
    selected=0;first=None;extra=False
    with ExitStack() as stack:
        f=stack.enter_context(src.open("rb"));mf=stack.enter_context(mfile.open("rb"))
        out=None
        if cs is not None:
            try:out=stack.enter_context(candidate.open("rb"))
            except OSError:candidate_status="unverified"
        for start in range(0,rows,BLOCK):
            n=min(BLOCK,rows-start);mb=mf.read(n);raw=f.read(n*width)
            if len(mb)!=n or len(raw)!=n*width or mb.count(0)+mb.count(1)!=n:
                raise ValueError("mask values or source extent differ")
            hm.update(mb);hs.update(raw);want=bytearray()
            for i,b in enumerate(mb):
                if b:want.extend(raw[i*width:(i+1)*width])
            he.update(want)
            if out is not None:
                try:
                    got=out.read(len(want));ha.update(got)
                    if first is None and got!=want:
                        q=next((i for i,(a,b) in enumerate(zip(want,got)) if a!=b),min(len(got),len(want)))
                        first=selected+q//width
                except OSError:candidate_status="unverified";out=None
            selected+=len(want)//width
        if f.read(1) or mf.read(1) or hs.hexdigest()!=col["sha256"] or hm.hexdigest()!=mask["sha256"]:
            raise ValueError("approved source or mask digest differs")
        if out is not None:
            try:extra=bool(out.read(1))
            except OSError:candidate_status="unverified"
    if candidate_status=="ok":
        if first is None and (extra or cs.st_size!=selected*width):first=min(selected,cs.st_size//width)
        candidate_status="match" if first is None else "differs"
    return {"received":col["received"],"status":candidate_status,"selected_rows":selected,"first_difference_row":first,
            "expected_sha256":he.hexdigest(),"received_sha256":ha.hexdigest() if candidate_status=="match" else None}

def review(plan,source,received):
    rows,mask,cols=parse(plan)
    source=Path(source).absolute();received=Path(received).absolute()
    for root in (source,received):
        if any(linked(p.lstat()) for p in (root,*root.parents)) or not root.is_dir():raise ValueError("ordinary roots")
    if source.resolve()==received.resolve():raise ValueError("separate roots required")
    result=[verify_column(rows,mask,c,source,received) for c in cols]
    return {"matched":all(x["status"]=="match" for x in result),"columns":result,"block_rows":BLOCK}

def unique(pairs):
    d={}
    for k,v in pairs:
        if k in d:raise ValueError("duplicate plan key")
        d[k]=v
    return d
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("plan",type=Path);p.add_argument("source",type=Path);p.add_argument("received",type=Path)
    p.add_argument("--require-plan-sha256",required=True);a=p.parse_args()
    try:
        with a.plan.open("rb") as f:raw=f.read(1024*1024+1)
        if len(raw)>1024*1024 or hashlib.sha256(raw).hexdigest()!=a.require_plan_sha256:raise ValueError("approved plan pin")
        result=review(json.loads(raw,object_pairs_hook=unique),a.source,a.received)
    except (OSError,ValueError,TypeError,RecursionError):return 2
    print(json.dumps(result,sort_keys=True))
    if any(c["status"]=="unverified" for c in result["columns"]):return 2
    return int(not result["matched"])
if __name__=="__main__":raise SystemExit(main())
