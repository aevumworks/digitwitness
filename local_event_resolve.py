"""Resolve explicit local time/zone/fold evidence; never infer an ambiguous instant."""
import argparse
import csv
from datetime import datetime, timezone
import hashlib
import io
import json
from pathlib import Path
import re
from zoneinfo import ZoneInfo
from instant_receipt import MAX_BYTES, MAX_ROWS, PIN, read

LOCAL = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}(?:\.[0-9]{1,6})?\Z")
ZONE = re.compile(r"[A-Za-z0-9_+.-]+(?:/[A-Za-z0-9_+.-]+){0,5}\Z")


def candidates(local, zone):
    result = {}
    for fold in (0, 1):
        utc = local.replace(tzinfo=zone, fold=fold).astimezone(timezone.utc)
        back = utc.astimezone(zone)
        if back.replace(tzinfo=None) == local and back.fold == fold:
            result[fold] = utc
    return result


def resolve(raw, pin):
    if len(raw) > MAX_BYTES or not PIN.fullmatch(pin) or hashlib.sha256(raw).hexdigest() != pin:
        raise ValueError("source unavailable or pin mismatch")
    rows = csv.reader(io.StringIO(raw.decode("utf-8"), newline=""), strict=True)
    if next(rows, None) != ["id","local_timestamp","zone","fold"]:
        raise ValueError("explicit local-time header required")
    known = {}
    seen = set()
    normalized = io.StringIO(newline="")
    writer = csv.writer(normalized, lineterminator="\n")
    writer.writerow(["id","timestamp"])
    counts = {"resolved": 0, "ambiguous": 0, "gap": 0, "invalid_fold": 0}
    for row in rows:
        if len(row)!=4 or len(seen)>=MAX_ROWS:
            raise ValueError("row shape or budget")
        key, local_text, zone_name, fold = row
        if not key or len(key)>256 or key in seen or not LOCAL.fullmatch(local_text) or fold not in ("","0","1"):
            raise ValueError("invalid row identity or time")
        if len(zone_name)>128 or not ZONE.fullmatch(zone_name) or any(s in (".","..") for s in zone_name.split("/")):
            raise ValueError("invalid zone name")
        seen.add(key)
        if zone_name not in known:
            if len(known)>=64:
                raise ValueError("zone roster budget")
            known[zone_name] = ZoneInfo(zone_name)
        choices = candidates(datetime.fromisoformat(local_text), known[zone_name])
        if not choices:
            counts["gap"] += 1
        elif fold == "" and len(choices)>1:
            counts["ambiguous"] += 1
        elif fold != "" and int(fold) not in choices:
            counts["invalid_fold"] += 1
        else:
            instant = next(iter(choices.values())) if fold=="" else choices[int(fold)]
            counts["resolved"] += 1
            writer.writerow([key,instant.isoformat().replace("+00:00","Z")])
    if not seen:
        raise ValueError("empty event roster")
    matched = counts["resolved"] == len(seen)
    payload = normalized.getvalue().encode() if matched else None
    if payload is not None and len(payload)>MAX_BYTES:
        raise ValueError("normalized byte budget")
    return {"matched":matched,"source_sha256":pin,"events":len(seen),**counts,
            "output_sha256":hashlib.sha256(payload).hexdigest() if payload is not None else None},payload


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("source",type=Path)
    p.add_argument("--require-source-sha256",required=True)
    p.add_argument("--out",type=Path,required=True)
    a=p.parse_args()
    try:
        if a.out.exists():
            raise ValueError("existing destination")
        result,payload=resolve(read(a.source),a.require_source_sha256)
        if payload is not None:
            with a.out.open("xb") as f:
                f.write(payload)
    except (ValueError, OSError, OverflowError, KeyError, csv.Error):
        p.exit(2,"local event qualification unavailable\n")
    print(json.dumps(result,sort_keys=True))
    return int(not result["matched"])


if __name__=="__main__":
    raise SystemExit(main())
