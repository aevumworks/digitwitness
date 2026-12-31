"""Independent ordered schema, stable-key row order and exact scalar table receipt."""
import argparse,hashlib,json
from pathlib import Path
from scalar_table_search import read

KINDS={'string':str,'int64':int,'bool':bool}

def table(data):
    if type(data) is not dict or set(data)!={'columns','rows'}:raise ValueError('explicit columns and rows')
    cols,rows=data['columns'],data['rows']
    if type(cols) is not list or not 1<=len(cols)<=128 or type(rows) is not list or len(rows)>100000:raise ValueError('table budget')
    names=[];kinds=[]
    for c in cols:
        if type(c) is not dict or set(c)!={'name','kind'} or type(c['name']) is not str or not 1<=len(c['name'])<=256 or type(c['kind']) is not str or c['kind'] not in KINDS:raise ValueError('bounded named scalar columns')
        names.append(c['name']);kinds.append(c['kind'])
    if len(set(names))!=len(names):raise ValueError('unique column names')
    for row in rows:
        if type(row) is not list or len(row)!=len(names):raise ValueError('rectangular table required')
        for kind,value in zip(kinds,row):
            if type(value) is not KINDS[kind] or (kind=='int64' and not -(2**63)<=value<2**63) or (kind=='string' and len(value)>4096):raise ValueError('exact nonnull scalar values')
    return names,dict(zip(names,kinds)),rows

def review(plan,observed):
    if type(plan) is not dict or set(plan)!={'key','columns','rows'} or type(plan['key']) is not str:raise ValueError('approved table and key')
    key=plan['key'];an,ak,ar=table({k:plan[k] for k in ('columns','rows')});bn,bk,br=table(observed)
    if key not in ak or ak[key] not in ('string','int64'):raise ValueError('stable key required')
    ids=[r[an.index(key)] for r in ar]
    if len(set(ids))!=len(ids):raise ValueError('approved keys unique')
    key_comparable=key in bk and bk[key]==ak[key]
    actual=[r[bn.index(key)] for r in br] if key_comparable else None
    duplicate_count=len(actual)-len(set(actual)) if key_comparable else None
    membership=set(ids)==set(actual) and duplicate_count==0 if key_comparable else None
    order=ids==actual if key_comparable else None
    extra=[n for n in bn if n not in ak];missing=[n for n in an if n not in bk];changed=[n for n in an if n in bk and ak[n]!=bk[n]]
    schema=an==bn and not changed
    wrong=[];values=None
    if key_comparable and duplicate_count==0:
        a={i:r for i,r in zip(ids,ar)};b={i:r for i,r in zip(actual,br)}
        compatible=[(an.index(n),bn.index(n),n) for n in an if n!=key and n in bk and ak[n]==bk[n]]
        for i in ids:
            if i in b:
                wrong.extend({'key':i,'column':n} for ai,bi,n in compatible if a[i][ai]!=b[i][bi])
        values=not wrong
    return {'matched':schema and order is True and values is True,'schema_matches':schema,
            'column_order_matches':an==bn,'extra_columns':extra,'missing_columns':missing,'changed_kinds':changed,
            'row_order_matches':order,'row_membership_matches':membership,'duplicate_keys':duplicate_count,
            'shared_compatible_values_match':values,'wrong_shared_cells':wrong}

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('plan',type=Path);p.add_argument('observed',type=Path);p.add_argument('--plan-sha256',required=True);a=p.parse_args()
    try:
        raw,plan=read(a.plan)
        if hashlib.sha256(raw).hexdigest()!=a.plan_sha256:raise ValueError('plan pin')
        _,obs=read(a.observed);r=review(plan,obs)
    except (ValueError,TypeError,OSError,RecursionError,OverflowError):p.exit(2,'table evidence unavailable\n')
    print(json.dumps(r,sort_keys=True));return int(not r['matched'])
if __name__=='__main__':raise SystemExit(main())
