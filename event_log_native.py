"""Local native JSON import on invented lifecycle events, never a remote dataset."""
import hashlib,itertools,json,os,tempfile
from pathlib import Path
os.environ['HF_HUB_OFFLINE']='1'
os.environ['HF_DATASETS_OFFLINE']='1'
os.environ['HF_HUB_DISABLE_TELEMETRY']='1'
from event_log_receipt import review

def cases():
    for field,order,shape in itertools.product(('payload','message'),(False,True),('uniform','heterogeneous','nested')):
        payloads=[{'state':'queued','count':1},{'state':'running','count':2},{'state':'done','count':3}]
        if shape=='heterogeneous':payloads=[{'count':1},{'state':'running'},{'done':True}]
        if shape=='nested':payloads=[{'job':{'count':1}},{'job':{'state':'running'}},{'job':{'count':3,'state':'done'}}]
        records=[dict(id=str(i+1),type=kind,**{field:p}) for i,(kind,p) in enumerate(zip(('JobQueued','JobStarted','JobFinished'),payloads))]
        if order:records.reverse()
        source=b'\n'.join(json.dumps(r).encode() for r in records)+b'\n'
        yield field,order,shape,source

def check(source,actual,field):
    try:
        return [review(source,json.dumps(actual,allow_nan=False).encode(),hashlib.sha256(source).hexdigest(),field,p) for p in ('strict','null-is-absent')]
    except (ValueError,TypeError,RecursionError):
        return None

def run_arrow():
    import pyarrow as pa
    import pyarrow.json as paj
    rows=[]
    for field,order,shape,source in cases():
        actual=paj.read_json(pa.BufferReader(source)).to_pylist()
        rows.append(dict(field=field,reversed=order,shape=shape,report=check(source,actual,field)))
    return dict(pyarrow=pa.__version__,cases=len(rows),strict_mismatches=sum(not r['report'][0]['matched'] for r in rows),nullable_mismatches=sum(not r['report'][1]['matched'] for r in rows),rows_sha256=hashlib.sha256(json.dumps(rows,sort_keys=True,separators=(',',':')).encode()).hexdigest())

def run_datasets():
    import datasets
    datasets.disable_progress_bars()
    rows=[]
    with tempfile.TemporaryDirectory() as temp:
        for i,(field,order,shape,source) in enumerate(cases()):
            path=Path(temp)/f'events{i}.jsonl';path.write_bytes(source)
            for mode in ('default','explicit'):
                try:
                    kwargs={} if mode=='default' else {'parse_agent_traces':False}
                    ds=datasets.load_dataset('json',data_files=str(path),split='train',cache_dir=temp,**kwargs)
                    report=check(source,list(ds),field)
                    status='match' if report is not None and report[1]['matched'] else 'mismatch'
                except datasets.exceptions.DatasetGenerationError as exc:
                    report=None
                    status=type(exc).__name__
                rows.append(dict(field=field,reversed=order,shape=shape,mode=mode,status=status,report=report))
    return dict(datasets=datasets.__version__,cases=len(rows),default_status={s:sum(r['mode']=='default' and r['status']==s for r in rows) for s in sorted(set(r['status'] for r in rows))},explicit_status={s:sum(r['mode']=='explicit' and r['status']==s for r in rows) for s in sorted(set(r['status'] for r in rows))},rows_sha256=hashlib.sha256(json.dumps(rows,sort_keys=True,separators=(',',':')).encode()).hexdigest())
if __name__=='__main__':
    import sys
    print(json.dumps(run_datasets() if sys.argv[1:] == ['datasets'] else run_arrow(),sort_keys=True,indent=2))
