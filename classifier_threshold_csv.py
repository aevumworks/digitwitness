"""Verify a complete ordered threshold CSV against approved integer score CSV."""
import argparse
import csv
import hashlib
import io
import json
import re
from pathlib import Path
from classifier_threshold_sweep import sweep


def table(data, header):
    reader=csv.reader(io.StringIO(data.decode("utf-8"),newline=""),strict=True)
    if next(reader,None)!=header:raise ValueError("unexpected CSV header")
    rows=[]
    for row in reader:
        if len(row)!=len(header):raise ValueError("unexpected CSV row width")
        rows.append(row)
    return rows


def integer(value):
    if not re.fullmatch(r"-?(?:0|[1-9][0-9]{0,19})",value):
        raise ValueError("exact decimal integer required")
    return int(value)


def verify(source, result, include_infinity):
    records=table(source,["score","label"])
    plan={"scores":[integer(x[0]) for x in records],"labels":[integer(x[1]) for x in records]}
    truth=sweep(plan)["rows"]
    if not include_infinity:truth=truth[1:]
    actual=[]
    for cut,fp,tp in table(result,["threshold","fp","tp"]):
        threshold=cut if cut=="+inf" else str(integer(cut))
        actual.append({"threshold":threshold,"fp":integer(fp),"tp":integer(tp)})
    return {"matched":truth==actual,"expected_count":len(truth),"observed_count":len(actual),
            "wrong_positions":[i for i in range(max(len(truth),len(actual)))
                               if i>=len(truth) or i>=len(actual) or truth[i]!=actual[i]]}


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("scores");p.add_argument("sha256");p.add_argument("thresholds")
    p.add_argument("--roster",choices=["finite","with-infinity"],required=True);a=p.parse_args()
    try:
        raw=Path(a.scores).read_bytes()
        if hashlib.sha256(raw).hexdigest()!=a.sha256:raise ValueError("source digest mismatch")
        result=verify(raw,Path(a.thresholds).read_bytes(),a.roster=="with-infinity")
    except (OSError,ValueError,UnicodeError,csv.Error) as exc:p.exit(2,f"Unavailable: {exc}\n")
    print(json.dumps(result,sort_keys=True));return int(not result["matched"])


if __name__=="__main__":raise SystemExit(main())
