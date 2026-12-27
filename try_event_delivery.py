"""Offline explicit-fold recovery and independently approved delivery check."""
import argparse
import csv
from datetime import datetime, timezone, timedelta
import hashlib
import io
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent


def encode(header, rows):
    buf = io.StringIO(newline="")
    writer = csv.writer(buf, lineterminator="\n")
    writer.writerow(header)
    writer.writerows(rows)
    return buf.getvalue().encode("utf-8")


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def trial(count=10000):
    # Independent synthetic ground truth: known UTC offsets declared
    # by the fixture, not obtained by the resolver under test.
    patterns = [
        ("2025-11-02T01:30:00","America/New_York","0",-240),
        ("2025-11-02T01:30:00","America/New_York","1",-300),
        ("2025-04-06T01:45:00","Australia/Lord_Howe","0",660),
        ("2025-04-06T01:45:00","Australia/Lord_Howe","1",630),
    ]
    assert 4 <= count <= 50000
    src, target = [], []
    for i in range(count):
        local, zone, fold, offset = patterns[i%4]
        key = f"event-{i:05}"
        src.append([key,local,zone,fold])
        utc = (datetime.fromisoformat(local)-timedelta(minutes=offset)).replace(tzinfo=timezone.utc)
        target.append([key,utc.isoformat().replace("+00:00","Z")])
    header = ["id","local_timestamp","zone","fold"]
    raw = encode(header,src)
    approval = encode(["id","timestamp"], target)
    with TemporaryDirectory() as tmp:
        folder = Path(tmp)
        approved = folder/"approved.csv"
        approved.write_bytes(approval)
        def cli(script,*args):
            q=subprocess.run([sys.executable,"-B",str(HERE/script),*map(str,args)],capture_output=True,timeout=40)
            return q.returncode,json.loads(q.stdout) if q.stdout else None
        def resolve(name,source_raw):
            source=folder/(name+"-source.csv")
            dest=folder/(name+"-normalized.csv")
            source.write_bytes(source_raw)
            code,result=cli("local_event_resolve.py",source,"--require-source-sha256",sha(source_raw),"--out",dest)
            assert source.read_bytes()==source_raw
            return code,result,dest
        good,receipt,dest=resolve("correct",raw)
        assert good==0 and receipt["resolved"]==count and dest.read_bytes()==approval
        good_code,good_review=cli("instant_receipt.py",approved,dest,"--require-approved-sha256",sha(approval))
        assert good_code==0 and good_review["matched"]
        altered=[row.copy() for row in src]
        altered[1][-1]="0"  # a plausible but incorrect explicit declaration
        code,receipt,bad=resolve("wrong-fold",encode(header,altered))
        assert code==0 and receipt["resolved"]==count
        changed_code,changed=cli("instant_receipt.py",approved,bad,"--require-approved-sha256",sha(approval))
        assert changed_code==1 and changed["changed_instant"]==1 and changed["missing"]==0
        altered[1][-1]=""
        code,receipt,missing=resolve("no-fold",encode(header,altered))
        assert code==1 and receipt["ambiguous"]==1 and not missing.exists()
        altered[1][1]="2025-03-09T02:30:00"
        code,receipt,gap=resolve("gap",encode(header,altered))
        assert code==1 and receipt["gap"]==1 and not gap.exists()
        assert approved.read_bytes()==approval and dest.read_bytes()==approval
        return {"events":count,"correct_resolution_exit":good,"correct_delivery_exit":good_code,
                "wrong_but_explicit_fold_resolution_exit":0,"wrong_fold_delivery_exit":changed_code,
                "changed_instant":changed["changed_instant"],"missing":changed["missing"],
                "no_fold_exit":1,"gap_exit":1,"originals_preserved":True}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--json",action="store_true")
    p.add_argument("--events",type=int,default=10000)
    a=p.parse_args()
    if not 4<=a.events<=50000:p.error("choose 4–50000 events")
    result=trial(a.events)
    if a.json:print(json.dumps(result,sort_keys=True))
    else:
        print(f"{a.events} events: exact delivery passed; one wrong explicit fold passed resolution but failed delivery.")
        print("Missing disambiguation and nonexistent local time refused. Source and approval unchanged.")
