"""Audit ordinary JSONL event identity after a tabular import."""
import argparse
from decimal import Decimal
import hashlib
import json
from pathlib import Path
from json_decimal_receipt import MAX_BYTES, MAX_ROWS, number, unique, constant

def decode(text):
    return json.loads(text,parse_int=number,parse_float=number,parse_constant=constant,object_pairs_hook=unique)

def normalized(value,nullable_fields,depth=0):
    if depth>32:raise ValueError('payload depth')
    if type(value) is dict:
        return ('object',tuple((k,normalized(v,nullable_fields,depth+1)) for k,v in sorted(value.items()) if not (nullable_fields and v is None)))
    if type(value) is list:
        return ('array',tuple(normalized(v,nullable_fields,depth+1) for v in value))
    if type(value) is Decimal:return ('number',value)
    if type(value) is bool:return ('boolean',value)
    if type(value) is str:return ('string',value)
    if value is None:return ('null',None)
    raise ValueError('JSON value required')

def roster(rows,field,nullable_fields):
    if type(rows) is not list or len(rows)>MAX_ROWS:raise ValueError('bounded row roster')
    result={}
    for pos,row in enumerate(rows):
        if type(row) is not dict or type(row.get('id')) is not str or not row['id'] or type(row.get('type')) is not str or field not in row or type(row[field]) is not dict:
            raise ValueError('event id, type and selected object required')
        if row['id'] in result:raise ValueError('duplicate event identity')
        result[row['id']]=(pos,row['type'],normalized(row[field],nullable_fields))
    return result

def review(approved,actual,pin,field,policy):
    if field not in ('payload','message') or policy not in ('strict','null-is-absent'):
        raise ValueError('explicit payload and null policy')
    if type(approved) is not bytes or type(actual) is not bytes or max(len(approved),len(actual))>MAX_BYTES or hashlib.sha256(approved).hexdigest()!=pin:
        raise ValueError('bounded pinned source')
    lines=approved.decode('utf8').split('\n')
    if lines[-1]=='':lines.pop()
    if not lines or len(lines)>MAX_ROWS or not all(line.strip() for line in lines):raise ValueError('nonempty JSONL')
    left=roster([decode(line) for line in lines],field,policy=='null-is-absent')
    right=roster(decode(actual.decode('utf8')),field,policy=='null-is-absent')
    missing=[v[0] for k,v in left.items() if k not in right]
    extra=[v[0] for k,v in right.items() if k not in left]
    type_changes=[v[0] for k,v in left.items() if k in right and v[1]!=right[k][1]]
    payload_changes=[v[0] for k,v in left.items() if k in right and v[2]!=right[k][2]]
    order_changes=[v[0] for k,v in left.items() if k in right and v[0]!=right[k][0]]
    return dict(approved_sha256=pin,field=field,policy=policy,expected_rows=len(left),observed_rows=len(right),missing=missing,extra=extra,type_changes=type_changes,payload_changes=payload_changes,order_changes=order_changes,matched=not any((missing,extra,type_changes,payload_changes,order_changes)))

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('approved',type=Path);p.add_argument('actual',type=Path);p.add_argument('--approved-sha256',required=True);p.add_argument('--field',choices=['payload','message'],required=True);p.add_argument('--policy',choices=['strict','null-is-absent'],required=True);a=p.parse_args()
    def read(path):
        with path.open('rb') as f:return f.read(MAX_BYTES+1)
    try:r=review(read(a.approved),read(a.actual),a.approved_sha256,a.field,a.policy)
    except (ValueError,TypeError,OSError,RecursionError):p.exit(2,'event evidence unavailable\n')
    print(json.dumps(r,sort_keys=True));return int(not r['matched'])
if __name__=='__main__':raise SystemExit(main())
