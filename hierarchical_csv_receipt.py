"""Check literal hierarchical CSV columns and per-row cell ownership."""
import argparse
import csv
import hashlib
import io
import json
from pathlib import Path
import sys

MAX_BYTES=8*1024*1024
MAX_ROWS=100_000
MAX_COLUMNS=128
MAX_CELLS=1_000_000


def project(raw, depth):
    if type(raw) is not bytes or len(raw)>MAX_BYTES or type(depth) is not int or not 1<=depth<=4:
        raise ValueError('bounded UTF-8 CSV and header depth required')
    reader=csv.reader(io.StringIO(raw.decode('utf-8-sig'),newline=''),strict=True)
    headers=[next(reader,None) for _ in range(depth)]
    if any(h is None for h in headers):raise ValueError('missing header rows')
    width=len(headers[0])
    if not 2<=width<=MAX_COLUMNS+1 or any(len(h)!=width for h in headers):raise ValueError('rectangular headers required')
    if not headers[0][0] or '\0' in headers[0][0] or len(headers[0][0])>256 or any(h[0]!='' for h in headers[1:]):raise ValueError('explicit first-column row identifier header')
    columns=[list(c) for c in zip(*(h[1:] for h in headers))]
    if any(not v or '\0' in v or len(v)>256 for c in columns for v in c) or len({tuple(c) for c in columns})!=len(columns):
        raise ValueError('unique nonempty hierarchical column names required')
    rows=[];seen=set()
    for row in reader:
        if not row or len(row)>width or len(rows)>=MAX_ROWS or (len(rows)+1)*(width-1)>MAX_CELLS:raise ValueError('row shape or budget')
        id=row[0]
        if not id or id in seen or len(id)>256 or any('\0' in v or len(v)>32768 for v in row):raise ValueError('unique literal row identity and bounded fields')
        seen.add(id)
        values=[v if v!='' else None for v in row[1:]]+[None]*(width-len(row))
        rows.append({'id':id,'values':values})
    return {'columns':columns,'rows':rows}


def padded_csv(raw,depth):
    expected=project(raw,depth)
    source=csv.reader(io.StringIO(raw.decode('utf-8-sig'),newline=''),strict=True)
    output=io.StringIO(newline='');writer=csv.writer(output,lineterminator='\r\n')
    width=len(expected['columns'])+1
    for row in source:writer.writerow(row+['']*(width-len(row)))
    result=output.getvalue().encode('utf-8')
    if project(result,depth)!=expected:raise ValueError('normalized CSV changed literal identity')
    return result


def shape(doc,depth):
    if type(doc) is not dict or set(doc)!={'columns','rows'}:raise ValueError('column and row roster required')
    columns=doc['columns'];rows=doc['rows']
    if type(columns) is not list or not 1<=len(columns)<=MAX_COLUMNS or type(rows) is not list or len(rows)>MAX_ROWS or len(rows)*len(columns)>MAX_CELLS:
        raise ValueError('bounded observed roster required')
    if any(type(c) is not list or len(c)!=depth or any(type(v) is not str or not v or '\0' in v or len(v)>256 for v in c) for c in columns) or len({tuple(c) for c in columns})!=len(columns):
        raise ValueError('explicit unique column tuples required')
    seen=set()
    for row in rows:
        if type(row) is not dict or set(row)!={'id','values'}:raise ValueError('row declaration')
        id=row['id'];values=row['values']
        if type(id) is not str or not id or id in seen or '\0' in id or len(id)>256 or type(values) is not list or len(values)!=len(columns):raise ValueError('unique literal row identity and full observed width required')
        if any(value is not None and (type(value) is not str or not value or '\0' in value or len(value)>32768) for value in values):raise ValueError('literal strings or null only')
        seen.add(id)
    return columns,rows


def review(raw,depth,observed):
    approved=project(raw,depth);cols_a,rows_a=shape(approved,depth);cols_b,rows_b=shape(observed,depth)
    columns_match=cols_a==cols_b
    row_order_match=[r['id'] for r in rows_a]==[r['id'] for r in rows_b]
    mismatches=lost=0;first=[]
    if columns_match and row_order_match:
        for i,(a,b) in enumerate(zip(rows_a,rows_b)):
            for j,(x,y) in enumerate(zip(a['values'],b['values'])):
                if x!=y:
                    mismatches+=1;lost+=x is not None and y is None
                    if len(first)<32:first.append([i,j])
    else:mismatches=lost=None
    return {'accepted':columns_match and row_order_match and mismatches==0,'columns_match':columns_match,
            'row_order_matches':row_order_match,'different_cells':mismatches,'lost_nonempty_cells':lost,'first_positions':first}


def bounded(path):
    with Path(path).open('rb') as f:raw=f.read(MAX_BYTES+1)
    if len(raw)>MAX_BYTES:raise ValueError('byte budget')
    return raw


def unique(pairs):
    out={}
    for k,v in pairs:
        if k in out:raise ValueError('duplicate JSON member')
        out[k]=v
    return out


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('source');p.add_argument('--header-depth',type=int,required=True);p.add_argument('--source-sha256',required=True)
    mode=p.add_mutually_exclusive_group(required=True);mode.add_argument('--observed');mode.add_argument('--emit-padded',action='store_true');a=p.parse_args()
    try:
        raw=bounded(a.source)
        if hashlib.sha256(raw).hexdigest()!=a.source_sha256:raise ValueError('approved source pin mismatch')
        if a.emit_padded:payload=padded_csv(raw,a.header_depth)
        else:result=review(raw,a.header_depth,json.loads(bounded(a.observed),object_pairs_hook=unique))
    except (OSError,ValueError,UnicodeError,TypeError,csv.Error,RecursionError):
        print('hierarchical CSV evidence unavailable',file=sys.stderr);return 2
    if a.emit_padded:sys.stdout.buffer.write(payload);return 0
    print(json.dumps(result,sort_keys=True));return 0 if result['accepted'] else 1

if __name__=='__main__':raise SystemExit(main())
