"""Review or create exact named-record cross product CSVs from pinned inputs."""
import argparse,csv,hashlib,io,json,os,re,tempfile
from pathlib import Path
from ordered_cross_receipt import expected,validate,unique

LIMIT=16*1024*1024

def bounded(path):
    with Path(path).open('rb') as f:raw=f.read(LIMIT+1)
    if len(raw)>LIMIT:raise ValueError('file budget')
    return raw

def table(raw,basis,is_output=False):
    reader=csv.reader(io.StringIO(raw.decode('utf-8-sig'),newline=''),strict=True)
    header=next(reader,None)
    if not header or len(set(header))!=len(header) or 'record' not in header:raise ValueError('unique record and component fields required')
    labels=set(header)-{'record'}
    if not labels<=set(basis) or (labels!=set(basis) if is_output else not 2<=len(labels)<=3):
        raise ValueError('explicit component columns required')
    fields=[(i,name) for i,name in enumerate(header) if name!='record'];rid=header.index('record');rows={}
    limit=2*10**18 if is_output else 10**9
    for cells in reader:
        if len(cells)!=len(header) or len(rows)>=100000:raise ValueError('bounded rectangular CSV required')
        rowid=cells[rid]
        if not rowid or len(rowid)>128 or rowid in rows:raise ValueError('nonempty unique record ID required')
        v={}
        for i,k in fields:
            if not re.fullmatch(r'-?(?:0|[1-9][0-9]{0,18})',cells[i]):raise ValueError('explicit integer token required')
            n=int(cells[i])
            if abs(n)>limit:raise ValueError('integer outside exact scope')
            v[k]=n
        rows[rowid]=v
    if not rows:raise ValueError('nonempty roster required')
    return rows

def approved(plan,raw_left,raw_right):
    if type(plan) is not dict or set(plan)!={'basis','missing','left_sha256','right_sha256'}:raise ValueError('explicit approved plan')
    basis=plan['basis']
    if type(basis) is not list or len(basis)!=3 or any(type(c) is not str for c in basis) or 'record' in basis:raise ValueError('invalid basis')
    validate({'basis':basis,'left':dict.fromkeys(basis,0),'right':dict.fromkeys(basis,0),'missing':plan['missing']})
    if hashlib.sha256(raw_left).hexdigest()!=plan['left_sha256'] or hashlib.sha256(raw_right).hexdigest()!=plan['right_sha256']:
        raise ValueError('approved source digest mismatch')
    a,b=table(raw_left,basis),table(raw_right,basis)
    if set(a)!=set(b):raise ValueError('source record rosters differ')
    return {k:expected({'basis':basis,'left':v,'right':b[k],'missing':'zero'}) for k,v in a.items()}

def compare(expected_rows,actual):
    common=expected_rows.keys()&actual.keys()
    changed=sum(expected_rows[k]!=actual[k] for k in common)
    components=sum(expected_rows[k][c]!=actual[k][c] for k in common for c in expected_rows[k])
    return {'accepted':expected_rows==actual,'expected_records':len(expected_rows),'observed_records':len(actual),
            'missing_records':len(expected_rows.keys()-actual.keys()),'extra_records':len(actual.keys()-expected_rows.keys()),
            'changed_records':changed,'changed_components':components}

def export(expected_rows,basis):
    buf=io.StringIO(newline='');w=csv.writer(buf,lineterminator='\r\n');w.writerow(['record',*basis])
    for ident,v in expected_rows.items():w.writerow([ident,*[v[c] for c in basis]])
    raw=buf.getvalue().encode('utf-8')
    if len(raw)>LIMIT or not compare(expected_rows,table(raw,basis,True))['accepted']:raise ValueError('generated output receipt failed')
    return raw

def publish(path,raw):
    p=Path(path);fd,name=tempfile.mkstemp(prefix='.cross-csv-',dir=p.parent);stage=Path(name)
    try:
        with os.fdopen(fd,'wb') as f:f.write(raw)
        if stage.read_bytes()!=raw:raise OSError('staged output differs')
        os.link(stage,p)
    finally:stage.unlink(missing_ok=True)

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('plan');p.add_argument('left');p.add_argument('right');p.add_argument('--plan-sha256',required=True)
    options=p.add_mutually_exclusive_group(required=True);options.add_argument('--received');options.add_argument('--out');a=p.parse_args()
    try:
        raw=bounded(a.plan)
        if hashlib.sha256(raw).hexdigest()!=a.plan_sha256:raise ValueError('approved plan digest')
        plan=json.loads(raw,object_pairs_hook=unique);wanted=approved(plan,bounded(a.left),bounded(a.right))
        if a.out:
            data=export(wanted,plan['basis']);r=compare(wanted,table(data,plan['basis'],True));publish(a.out,data)
        else:data=bounded(a.received);r=compare(wanted,table(data,plan['basis'],True))
        r['output_sha256']=hashlib.sha256(data).hexdigest()
    except (OSError,ValueError,TypeError,KeyError,RecursionError,csv.Error):print(json.dumps({'status':'unavailable'}));return 2
    print(json.dumps(r,sort_keys=True));return int(not r['accepted'])
if __name__=='__main__':raise SystemExit(main())
