"""Ordered Parquet metadata-only sidecar receipt, using trusted synthetic/local source bytes."""
import argparse,hashlib,json,re
from pathlib import Path
MAX_FILE=64*1024*1024
MAX_TOTAL=256*1024*1024
MAX_GROUPS=10000
def pin(raw):return hashlib.sha256(raw).hexdigest()
def unique(pairs):
    d={}
    for k,v in pairs:
        if k in d:raise ValueError("duplicate plan key")
        d[k]=v
    return d
def approved(plan,expected):
    if type(plan) is not bytes or not 1<=len(plan)<=65536 or pin(plan)!=expected:raise ValueError("approved plan digest")
    p=json.loads(plan.decode("utf8"),object_pairs_hook=unique)
    if type(p) is not dict or set(p)!={"files"} or type(p["files"]) is not list or not 1<=len(p["files"])<=128:raise ValueError("approved source order")
    seen=set()
    for f in p["files"]:
        if type(f) is not dict or set(f)!={"name","sha256"} or type(f["name"]) is not str or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,123}\.parquet",f["name"]) or f["name"].casefold() in seen or type(f["sha256"]) is not str or not re.fullmatch(r"[0-9a-f]{64}",f["sha256"]):raise ValueError("approved file identity")
        seen.add(f["name"].casefold())
    return p["files"]
def review(plan,expected,source_data,sidecar):
    import pyarrow as pa
    import pyarrow.parquet as pq
    files=approved(plan,expected)
    if type(source_data) is not dict or set(source_data)!={f["name"] for f in files}:raise ValueError("source set")
    if any(type(d) is not bytes or not 1<=len(d)<=MAX_FILE for d in [sidecar,*source_data.values()]) or sum(map(len,source_data.values()))+len(sidecar)>MAX_TOTAL:raise ValueError("bounded data")
    originals=[];chunks=0
    for f in files:
        data=source_data[f["name"]]
        if pin(data)!=f["sha256"]:raise ValueError("approved source digest")
        m=pq.read_metadata(pa.BufferReader(data))
        # Only local source files with their own physical columns; virtual nested sidecars aren't sources.
        if not 1<=m.num_columns<=4096 or not 1<=m.num_row_groups<=MAX_GROUPS:raise ValueError("bounded data source")
        chunks+=m.num_columns*m.num_row_groups
        if chunks>200000:raise ValueError("column chunk budget")
        if any(m.row_group(i).column(j).file_path not in ("",None) for i in range(m.num_row_groups) for j in range(m.num_columns)):raise ValueError("external source rowgroup")
        m.set_file_path(f["name"])  # only the in-memory metadata object
        originals.append(m)
    total=sum(m.num_row_groups for m in originals)
    if total>MAX_GROUPS:raise ValueError("rowgroup budget")
    observed=pq.read_metadata(pa.BufferReader(sidecar))
    metadata_only=len(sidecar)>=12 and sidecar[:4]==b"PAR1" and sidecar[-4:]==b"PAR1" and int.from_bytes(sidecar[-8:-4],"little")==len(sidecar)-12
    first=originals[0]
    if not all(first.schema.equals(m.schema) for m in originals):raise ValueError("approved source schemas disagree")
    schema=first.schema.equals(observed.schema)
    version=first.format_version==observed.format_version
    kv=first.metadata==observed.metadata
    expected_groups=[m.row_group(i) for m in originals for i in range(m.num_row_groups)]
    differing=[];paths=[]
    for i,(a,b) in enumerate(zip(expected_groups,(observed.row_group(j) for j in range(min(total,observed.num_row_groups))))):
        if not a.equals(b):differing.append(i)
        if a.num_columns!=b.num_columns or any(a.column(j).file_path!=b.column(j).file_path for j in range(a.num_columns)):paths.append(i)
    count_match=total==observed.num_row_groups and sum(m.num_rows for m in originals)==observed.num_rows
    return {"matched":metadata_only and schema and kv and version and count_match and not differing and not paths,"metadata_only":metadata_only,"format_version_matches":version,"schema_matches":schema,"first_key_values_match":kv,"row_group_count_matches":count_match,"expected_groups":total,"observed_groups":observed.num_row_groups,"different_group_ordinals":differing,"wrong_file_path_group_ordinals":paths,"approved_sha256":expected,"sidecar_sha256":pin(sidecar),"scope":"pyarrow exposed schema, first-file key-values and ordered rowgroup equality; not data content equivalence or validation of unexposed footer fields"}


def read(path,limit):
    with path.open("rb") as f:data=f.read(limit+1)
    if len(data)>limit:raise ValueError("byte budget")
    return data

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("approved",type=Path)
    parser.add_argument("source_directory",type=Path)
    parser.add_argument("sidecar",type=Path)
    parser.add_argument("--require-approved-sha256",required=True)
    a=parser.parse_args()
    try:
        plan=read(a.approved,65536)
        files=approved(plan,a.require_approved_sha256)
        sidecar=read(a.sidecar,MAX_FILE)
        remaining=MAX_TOTAL-len(sidecar)
        source={}
        for f in files:
            data=read(a.source_directory/f["name"],min(remaining,MAX_FILE))
            source[f["name"]]=data
            remaining-=len(data)
        r=review(plan,a.require_approved_sha256,source,sidecar)
    except (ValueError,TypeError,RuntimeError,OSError,ImportError,OverflowError,RecursionError):
        parser.exit(2,"Parquet sidecar evidence unavailable\n")
    print(json.dumps(r,sort_keys=True))
    return int(not r["matched"])
if __name__=="__main__":raise SystemExit(main())
