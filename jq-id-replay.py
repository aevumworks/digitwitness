"""Reproduce integer identity loss between jq filters on a fixed fixture."""
import json
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parent
FILTERS = {
    "identity": ".",
    "numeric_conversion": "map(.id |= tonumber)",
    "add_zero": "map(.id |= .+0)",
    "unique": "unique_by(.id)",
    "add_zero_then_unique": "map(.id |= .+0) | unique_by(.id)",
    "text_then_unique": "map(.id |= tostring) | unique_by(.id)",
}


def replay():
    source = (ROOT / "examples/sqlite-numeric-ids.json").read_bytes()
    before = {row["label"]: row["id"] for row in json.loads(source)}
    if len(before) != 5 or len(set(before.values())) != 5:
        raise ValueError("unexpected synthetic fixture")
    version = subprocess.run(["jq", "--version"], check=True, capture_output=True,
                             text=True, timeout=5).stdout.strip()
    results = {}
    for name, filt in FILTERS.items():
        proc = subprocess.run(["jq", "-ce", filt], input=source, capture_output=True,
                              check=True, timeout=5)
        rows = json.loads(proc.stdout)  # Python integers remain exact.
        after = {row["label"]: int(row["id"]) for row in rows}
        if len(after) != len(rows) or not after.keys() <= before.keys():
            raise ValueError("unexpected row identity")
        if any(type(row["id"]) not in (int, str) or str(int(row["id"])) != str(row["id"])
               for row in rows):
            raise ValueError("unexpected integer token")
        results[name] = {"rows": len(rows),
                         "distinct_integer_values": len(set(after.values())),
                         "missing_labels": sorted(before.keys() - after.keys()),
                         "changed_labels": sorted(k for k, v in after.items() if v != before[k])}
    return {"jq": version, "source_rows": len(before), "filters": results}


if __name__ == "__main__":
    print(json.dumps(replay(), indent=2))
