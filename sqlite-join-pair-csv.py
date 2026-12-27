"""Project literal row IDs from bounded UTF-8 CSVs into the join-pair receipt."""
import argparse
import csv
import hashlib
import io
import json
from pathlib import Path
import stat
import subprocess
import sys
from tempfile import TemporaryDirectory

ROOT=Path(__file__).resolve().parent
LIMIT=1_048_576
MAX_ROWS=4096


def read_bytes(path):
    if path.is_symlink() or not stat.S_ISREG(path.stat().st_mode):
        raise ValueError("ordinary local file required")
    with path.open("rb") as f:raw=f.read(LIMIT+1)
    if len(raw)>LIMIT:raise ValueError("CSV exceeds budget")
    return raw


def project(raw,left,right):
    # Use Python's native comma/quote dialect with newline translation disabled.
    # Input data is never interpreted as a number, Excel formula or SQL.
    reader=csv.reader(io.StringIO(raw.decode("utf-8-sig"),newline=""),strict=True)
    header=next(reader,None)
    if not header or len(header)>128 or len(set(header))!=len(header) or any(not x or "\0" in x for x in header):
        raise ValueError("ambiguous CSV header")
    if left==right or left not in header or right not in header:
        raise ValueError("two distinct approved column names required")
    i,j=header.index(left),header.index(right)
    pairs=[]
    for row in reader:
        if len(row)!=len(header) or len(pairs)>=MAX_ROWS:
            raise ValueError("CSV row shape or number outside scope")
        pair=[row[i],row[j]]
        if any(not v or "\0" in v or len(v.encode("utf-16-le"))//2>256 for v in pair):
            raise ValueError("expected bounded literal row identities")
        pairs.append(pair)
    return pairs


def review(approved,observed,left,right,pin=None):
    a=read_bytes(approved);a_sha=hashlib.sha256(a).hexdigest()
    if pin is not None and pin!=a_sha:raise ValueError("approved CSV pin mismatch")
    approved_pairs=project(a,left,right)
    b=read_bytes(observed);b_sha=hashlib.sha256(b).hexdigest()
    observed_pairs=project(b,left,right)
    with TemporaryDirectory() as tmp:
        root=Path(tmp);x=root/"approved.json";y=root/"observed.json"
        for path,pairs in ((x,approved_pairs),(y,observed_pairs)):
            path.write_bytes(json.dumps(pairs,ensure_ascii=False,separators=(",",":")).encode("utf8"))
        projected_pin=hashlib.sha256(x.read_bytes()).hexdigest()
        r=subprocess.run(["node",str(ROOT/"sqlite-join-pair-receipt.mjs"),str(x),str(y),
                          "--require-approved-sha256",projected_pin],capture_output=True,timeout=15)
        if r.returncode not in (0,1):raise ValueError("projected pair evidence unavailable")
        result=json.loads(r.stdout)
        if (r.returncode==0)!=result["matches"]:raise ValueError("inconsistent receipt")
        return {**result,"approvedCsvSha256":a_sha,"observedCsvSha256":b_sha}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("approved",type=Path);p.add_argument("observed",type=Path)
    p.add_argument("--left-column",default="left_id")
    p.add_argument("--right-column",default="right_id")
    p.add_argument("--require-approved-sha256")
    a=p.parse_args()
    try:r=review(a.approved,a.observed,a.left_column,a.right_column,a.require_approved_sha256)
    except (OSError,ValueError,UnicodeError,csv.Error,subprocess.SubprocessError,RecursionError):
        p.exit(2,"CSV join pair evidence unavailable\n")
    print(json.dumps(r,sort_keys=True))
    return int(not r["matches"])


if __name__=="__main__":raise SystemExit(main())
