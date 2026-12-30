"""Verify the logical ordered pandas index and data-column roster of a captured table."""
import argparse,hashlib,json
from pathlib import Path


def scalar(v):
    if type(v) is int and -(2**63)<=v<2**63:return ('integer',v)
    if type(v) is str and len(v)<=4096:return ('text',v)
    raise ValueError('bounded exact text/int identity required')


def normalized(value):
    if type(value) is not dict or set(value)!={'names','keys','columns','index_kind'}:raise ValueError('capture fields')
    names=value['names'];keys=value['keys'];columns=value['columns'];kind=value['index_kind']
    if type(names) is not list or not 1<=len(names)<=8 or any(n is not None and (type(n) is not str or len(n)>4096) for n in names):raise ValueError('index names')
    if type(columns) is not list or not 1<=len(columns)<=1000 or len(set(columns))!=len(columns) or any(type(c) is not str or len(c)>4096 for c in columns):raise ValueError('data column roster')
    if type(keys) is not list or len(keys)>100000 or any(type(k) is not list or len(k)!=len(names) for k in keys):raise ValueError('ordered complete keys')
    if kind not in ('RangeIndex','Index','MultiIndex') or (kind=='MultiIndex')!=(len(names)>1):raise ValueError('index representation')
    return names,[tuple(map(scalar,k)) for k in keys],columns,kind


def review(approved,observed):
    n,k,c,t=normalized(approved);nn,kk,cc,tt=normalized(observed)
    changes=[i+1 for i in range(max(len(k),len(kk))) if i>=len(k) or i>=len(kk) or k[i]!=kk[i]]
    return {'matches':n==nn and c==cc and not changes,'names_match':n==nn,'columns_match':c==cc,'index_kind_matches':t==tt,'changed_key_ordinals':changes,'expected_rows':len(k),'observed_rows':len(kk),'scope':'ordered_index_keys_names_data_column_roster'}


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('approved',type=Path);p.add_argument('observed',type=Path);p.add_argument('--require-approved-sha256',required=True);a=p.parse_args()
    def read(p):
        with p.open('rb') as f:b=f.read(16*1024*1024+1)
        if len(b)>16*1024*1024:raise ValueError('capture budget')
        return b
    try:
        x,y=read(a.approved),read(a.observed)
        if hashlib.sha256(x).hexdigest()!=a.require_approved_sha256:raise ValueError('approval digest')
        r=review(json.loads(x),json.loads(y))
    except (ValueError,TypeError,OSError,RecursionError):p.exit(2,'index evidence unavailable\n')
    print(json.dumps(r,sort_keys=True));return int(not r['matches'])
if __name__=='__main__':raise SystemExit(main())
