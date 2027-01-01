"""Exact decimal epoch seconds from explicitly approved integer temporal units."""
SCALES={"s":1,"ms":1000,"us":1_000_000,"ns":1_000_000_000}
def epoch_decimal(value,unit):
    if unit not in (*SCALES,"day"):raise ValueError("explicit temporal unit required")
    if value is None:return None
    if type(value)!=int:raise ValueError("integer native tick required")
    bits=32 if unit=="day" else 64
    if not -(1<<(bits-1))<=value<(1<<(bits-1)):
        raise ValueError("native integer range")
    if unit=="day":return str(value*86400)
    scale=SCALES[unit];whole,frac=divmod(abs(value),scale)
    sign="-" if value<0 else ""
    if not frac:return sign+str(whole)
    digits=len(str(scale))-1
    return sign+str(whole)+"."+str(frac).zfill(digits).rstrip("0")

def project(rows,unit):
    if unit not in (*SCALES,"day"):raise ValueError("explicit temporal unit required")
    if not isinstance(rows,list) or len(rows)>100000:raise ValueError("bounded row roster")
    seen=set();out=[];nonnegative=[]
    for row in rows:
        if not isinstance(row,(tuple,list)) or len(row)!=2 or not isinstance(row[0],str) or not row[0] or row[0] in seen:
            raise ValueError("unique row identity required")
        ident,ticks=row;seen.add(ident)
        out.append((ident,epoch_decimal(ticks,unit)))
        if ticks is not None and ticks>=0:nonnegative.append(ident)
    return {"rows":out,"nonnegative_ids":nonnegative}

def main():
    import argparse,csv,io,json,re
    from pathlib import Path
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("csvfile",type=Path);p.add_argument("--unit",choices=(*SCALES,"day"),required=True)
    a=p.parse_args()
    try:
        with a.csvfile.open("rb") as f:data=f.read(2*1024*1024+1)
        if len(data)>2*1024*1024:raise ValueError("file budget")
        reader=csv.reader(io.StringIO(data.decode("utf-8"),newline=""),strict=True)
        if next(reader,None)!=["id","ticks"]:raise ValueError("exact CSV header required")
        rows=[]
        for row in reader:
            if len(row)!=2 or len(rows)>=100000:raise ValueError("bounded row")
            ident,tick=row
            if tick and (len(tick)>20 or re.fullmatch(r"-?(0|[1-9][0-9]*)",tick,re.ASCII) is None):
                raise ValueError("canonical integer ticks required")
            rows.append((ident,int(tick) if tick else None))
        result=project(rows,a.unit)
    except (ValueError,OSError,UnicodeError,csv.Error):
        p.exit(2,"Epoch projection unavailable\n")
    print(json.dumps(result,ensure_ascii=True,sort_keys=True))
    return 0
if __name__=="__main__":raise SystemExit(main())
