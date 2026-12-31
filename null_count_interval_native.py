"""Real PyArrow flat-column Parquet metadata and independent decoded truth."""
import hashlib,itertools,json,tempfile
from pathlib import Path
import pyarrow as pa
import pyarrow.parquet as pq
from null_count_interval_receipt import bounds,review

def run():
    rows=[]
    patterns=[([1,2,3],[4,5],[6]),([None,2,3],[4,None],[None]),([None,None],[4,5],[None,7,8])]
    with tempfile.TemporaryDirectory() as d:
        for pattern,flags,reverse in itertools.product(range(len(patterns)),itertools.product((False,True),repeat=3),(False,True)):
            plan=[];truth=0
            for i,(vals,flag) in enumerate(zip(patterns[pattern],flags)):
                path=Path(d)/f'{i}.parquet'
                pq.write_table(pa.table({'v':pa.array(vals,type=pa.int64())}),path,write_statistics=flag,row_group_size=2)
                before=hashlib.sha256(path.read_bytes()).hexdigest()
                f=pq.ParquetFile(path);truth+=f.read()['v'].null_count
                for j in range(f.metadata.num_row_groups):
                    group=f.metadata.row_group(j);stat=group.column(0).statistics
                    n=stat.null_count if stat is not None and stat.has_null_count else None
                    plan.append(dict(id=f'{i}:{j}',rows=group.num_rows,null_count=n))
                if before!=hashlib.sha256(path.read_bytes()).hexdigest():raise ValueError('input changed')
            if reverse:plan.reverse()
            r=bounds(plan)
            if not r['lower']<=truth<=r['upper']:raise ValueError('decoded truth outside interval')
            claim=sum(p['null_count'] or 0 for p in plan)
            naive=review(plan,dict(lower=claim,upper=claim,exact=claim))
            rows.append(dict(pattern=pattern,flags=flags,reversed=reverse,ref=r,actual_nulls=truth,optimistic_claim=claim,unsupported=naive['unsupported_exact'],incorrect=claim!=truth))
    return dict(pyarrow=pa.__version__,cases=len(rows),files=len(rows)*3,unsupported_exact=sum(r['unsupported'] for r in rows),wrong_optimistic_count=sum(r['incorrect'] for r in rows),covered=sum(r['ref']['lower']<=r['actual_nulls']<=r['ref']['upper'] for r in rows),rows_sha256=hashlib.sha256(json.dumps(rows,sort_keys=True,separators=(',',':')).encode()).hexdigest())
if __name__=='__main__':print(json.dumps(run(),sort_keys=True,indent=2))
