def varint(b, i):
    n=0
    for shift in range(0,70,7):
        if i>=len(b): raise ValueError("truncated")
        v=b[i];i+=1;n|=(v&127)<<shift
        if v<128:
            if n>=1<<64: raise ValueError("overflow")
            return n,i
    raise ValueError("overflow")

def fields(b):
    d={};i=0
    while i<len(b):
        k,i=varint(b,i); num,wire=k>>3,k&7
        if not num: raise ValueError("invalid tag")
        if wire==0: val,i=varint(b,i)
        elif wire in (1,2,5):
            if wire==2: l,i=varint(b,i)
            else:l=8 if wire==1 else 4
            if i+l>len(b):raise ValueError("truncated")
            val=b[i:i+l];i+=l
        else:raise ValueError("unknown wire")
        d.setdefault(num,[]).append(val)
    return d

def get(d,k,default=None):
    v=d.get(k,[])
    if not v:
        if default is not None:return default
        raise ValueError("missing")
    if len(v)!=1:raise ValueError("duplicate")
    return v[0]


WIDTHS = tuple(range(1,25)) + (26,28,30,32,40,48,56,64)
MAX_FILE = 16 * 1024 * 1024
MAX_ROWS = 1_000_000


def direct_unsigned(data, expected):
    """Decode just RLEv2 direct and short-repeat; fail closed otherwise."""
    if not 0 < expected <= MAX_ROWS:
        raise ValueError("row budget exceeded")
    i = 0
    n = bad = first = 0
    while i < len(data):
        h = data[i]
        i += 1
        mode = h >> 6
        if mode == 0:
            width, count = ((h >> 3) & 7) + 1, (h & 7) + 3
            if i + width > len(data):
                raise ValueError("truncated short repeat")
            values = [int.from_bytes(data[i:i+width], "big")] * count
            i += width
        elif mode == 1:
            if i == len(data):
                raise ValueError("truncated direct header")
            width, count = WIDTHS[(h >> 1)&31], (((h&1)<<8)|data[i])+1
            i += 1
            length = (count * width + 7)//8
            if i+length > len(data):
                raise ValueError("truncated direct body")
            packed = int.from_bytes(data[i:i+length], "big")
            values = [(packed >> (length*8-(j+1)*width)) & ((1<<width)-1) for j in range(count)]
            i += length
        else:
            raise ValueError("unsupported RLEv2 mode")
        if n + count > expected:
            raise ValueError("more values than declared rows")
        for v in values:
            zeros = v & 7
            nanos = (v >> 3) * (10 ** (zeros+1) if zeros else 1)
            n += 1
            if nanos >= 1000000000:
                bad += 1
                if not first:
                    first = n
    if n != expected:
        raise ValueError("row count mismatch")
    return n, bad, first


def audit(b):
    """Audit fraction ranges, not full timestamp decoding or ORC validity."""
    if not 4 < len(b) <= MAX_FILE or b[:3] != b"ORC" or not 0 < b[-1] <= len(b)-4:
        raise ValueError("invalid file envelope")
    end = len(b)-1-b[-1]
    ps = fields(b[end:-1])
    if get(ps,2,0) != 0 or get(ps,4) != b"\x00\x0c" or get(ps,8000) != b"ORC":
        raise ValueError("only uncompressed ORC 0.12 supported")
    start = end-get(ps,1)
    body_end = start-get(ps,5,0)
    if not 3 <= body_end <= start < end:
        raise ValueError("invalid footer extent")
    ft = fields(b[start:end])
    if 10 in ft or 11 in ft:
        raise ValueError("encrypted/extended footer unsupported")
    types = [fields(t) for t in ft.get(4,[])]
    if len(types)!=2 or get(types[0],1)!=12 or get(types[0],2)!=b"\x01" or get(types[1],1) not in (9,18):
        raise ValueError("only one flat timestamp column supported")
    if not 0 < get(ft,6) <= MAX_ROWS:
        raise ValueError("row budget exceeded")
    total = wrong = first_bad = 0
    prev = 3
    stripes = ft.get(3,[])
    if not stripes:
        raise ValueError("empty file")
    for s in stripes:
        st = fields(s)
        offset, index, data, footer, rows = [get(st,k) for k in range(1,6)]
        endstreams = offset+index+data
        if not prev <= offset < endstreams < endstreams+footer <= body_end or not 0 < rows <= MAX_ROWS-total or 6 in st or 7 in st:
            raise ValueError("unsupported stripe extent")
        prev = endstreams+footer
        sf = fields(b[endstreams:prev])
        columns = [fields(c) for c in sf.get(2,[])]
        if len(columns)!=2 or get(columns[1],1)!=2 or 4 in sf:
            raise ValueError("unsupported column encoding")
        found = None
        seen = set()
        for stream in sf.get(1,[]):
            meta = fields(stream)
            kind,col,ln = get(meta,1),get(meta,2,0),get(meta,3)
            if offset+ln>endstreams or (kind,col) in seen or col not in (0,1) or kind not in (1,5,6,7,8):
                raise ValueError("unsupported or duplicate stream")
            seen.add((kind,col))
            if kind==5 and col==1:
                found=b[offset:offset+ln]
            offset += ln
        if offset!=endstreams or found is None or (1,1) not in seen:
            raise ValueError("missing/invalid stream")
        n,bad,first=direct_unsigned(found, rows)
        if not first_bad and first:
            first_bad = total+first
        total+=n;wrong+=bad
    if total!=get(ft,6) or prev>body_end:
        raise ValueError("file row count mismatch")
    return {"rows":total,"invalid_fractions":wrong,"first_invalid_row":first_bad or None,"accepted":wrong==0}


def main():
    import argparse, hashlib, json
    from pathlib import Path
    p=argparse.ArgumentParser(description="Audit unsigned stored ORC timestamp nanosecond fractions (limited subset)")
    p.add_argument("file",type=Path)
    a=p.parse_args()
    try:
        with a.file.open("rb") as f:
            b=f.read(MAX_FILE+1)
        result=audit(b)
        print(json.dumps(dict(result,sha256=hashlib.sha256(b).hexdigest()),sort_keys=True))
        return 0 if result["accepted"] else 1
    except (ValueError,OSError,TypeError,IndexError):
        p.exit(2,"unsupported or invalid ORC input; no acceptance finding\n")


if __name__=="__main__":
    raise SystemExit(main())
