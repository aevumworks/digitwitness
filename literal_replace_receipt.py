"""Check literal text replacements against approved row IDs and explicit case policy."""
import argparse
import hashlib
import json
from pathlib import Path
from scalar_table_search import read, MAX_BYTES, MAX_ROWS

ASCII_FOLD = str.maketrans("ABCDEFGHIJKLMNOPQRSTUVWXYZ", "abcdefghijklmnopqrstuvwxyz")
MAX_TEXT = 32768

def _text(value):
    if value is not None and (type(value) is not str or len(value)>MAX_TEXT):
        raise ValueError("bounded text or null required")
    return value

def _row(row):
    if type(row) is not dict or set(row)!={"id","text"}:
        raise ValueError("row requires id and text")
    i=row["id"]
    if type(i) is not str or not 1<=len(i)<=256:
        raise ValueError("bounded string row ID required")
    return i,_text(row["text"])

def _literal(source,pattern,replacement,n,mode):
    if source is None or n==0:
        return source
    hay,needle=(source.translate(ASCII_FOLD),pattern.translate(ASCII_FOLD)) if mode=="ascii-insensitive" else (source,pattern)
    available=hay.count(needle)
    count=available if n==-1 else min(n,available)
    if len(source)+count*(len(replacement)-len(pattern))>MAX_TEXT:
        raise ValueError("replacement exceeds text budget")
    parts=[];start=0
    for _ in range(count):
        pos=hay.find(needle,start)
        parts.extend((source[start:pos],replacement))
        start=pos+len(needle)
    parts.append(source[start:])
    return "".join(parts)

def expected(plan):
    if type(plan) is not dict or set(plan)!={"pattern","replacement","n","case_mode","rows"}:
        raise ValueError("explicit literal replacement contract required")
    pattern,replacement,n,mode,rows=(plan[k] for k in ("pattern","replacement","n","case_mode","rows"))
    if (type(pattern) is not str or not 1<=len(pattern)<=MAX_TEXT or type(replacement) is not str
        or len(replacement)>MAX_TEXT or type(n) is not int or not -1<=n<=MAX_TEXT
        or mode not in ("sensitive","ascii-insensitive") or (mode=="ascii-insensitive" and not pattern.isascii())
        or type(rows) is not list or len(rows)>MAX_ROWS):
        raise ValueError("unsupported literal replacement contract")
    wanted={};total=0
    for row in rows:
        i,source=_row(row)
        if i in wanted:raise ValueError("duplicate approved row ID")
        value=_literal(source,pattern,replacement,n,mode)
        total+=len(value) if value is not None else 0
        if total>MAX_BYTES:raise ValueError("aggregate replacement budget")
        wanted[i]=value
    return wanted

def review(plan,observed):
    wanted=expected(plan)
    if type(observed) is not list or len(observed)>MAX_ROWS:
        raise ValueError("bounded observed roster required")
    actual={};duplicates=0
    for row in observed:
        i,value=_row(row)
        if i in actual:duplicates+=1
        else:actual[i]=value
    changed=sorted(i for i in wanted.keys()&actual.keys() if wanted[i]!=actual[i])
    missing=sorted(wanted.keys()-actual.keys());extra=sorted(actual.keys()-wanted.keys())
    return {"matched":not (changed or missing or extra or duplicates),"rows":len(wanted),
            "observed_rows":len(observed),"changed_ids":changed,"missing_ids":missing,
            "extra_ids":extra,"duplicate_occurrences":duplicates}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("plan",type=Path);p.add_argument("observed",type=Path)
    p.add_argument("--plan-sha256",required=True);a=p.parse_args()
    try:
        raw,plan=read(a.plan)
        if hashlib.sha256(raw).hexdigest()!=a.plan_sha256:raise ValueError("approved digest mismatch")
        _,observed=read(a.observed);result=review(plan,observed)
    except (OSError,ValueError,TypeError,RecursionError):p.exit(2,"literal replacement evidence unavailable\n")
    print(json.dumps(result,sort_keys=True));return int(not result["matched"])

if __name__=="__main__":raise SystemExit(main())
