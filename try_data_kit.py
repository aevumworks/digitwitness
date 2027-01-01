"""Try the portable data kit on captured numeric output and literal CSVs."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile

from build_data_kit import build

ROOT = Path(__file__).resolve().parent
CAPTURE_PIN = "eb60699c105ed62a0a28b7cc8c7767136ef94dea12cce58dda3d3ce0dbc9b0da"


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def run():
    raw = (ROOT / "duration-unit-2144-captured.json").read_bytes()
    if digest(raw) != CAPTURE_PIN:
        raise ValueError("native capture differs from its fixed source")
    captures = json.loads(raw)
    cases = {row["case"]: row for row in captures["cases"]}
    if captures["pydantic"] != "2.14.4":
        raise ValueError("wrong source version")
    with tempfile.TemporaryDirectory(prefix="data kit demo ") as temp:
        root = Path(temp) / "数据交付"
        root.mkdir()
        kit = root / "data.pyz"
        kit.write_bytes(build())

        def write(name, data):
            path = root / name
            path.write_bytes(data)
            return path

        def call(command, args, code):
            before = {p: p.read_bytes() for p in root.iterdir()}
            result = subprocess.run([sys.executable, "-I", "-S", "-B", str(kit), command,
                                     *map(str, args)], cwd=root, capture_output=True, timeout=20)
            if result.returncode != code or before != {p: p.read_bytes() for p in root.iterdir()}:
                raise ValueError("unexpected verdict or modified input")
            return result.stdout

        print(f"Portable kit: {kit.stat().st_size:,} bytes, no third-party libraries")
        print("Recorded Pydantic 2.14.4 JSON, original numeric tokens retained:")
        for name, code, count in (("milliseconds-builtin-adapter", 0, 0),
                                  ("milliseconds-subclass-adapter", 1, 11)):
            case = cases[name]
            approved = write("approved.json", json.dumps(case["plan"]).encode())
            received = write("received.json", case["received_json"].encode())
            report = json.loads(call("duration", [approved, received, "--require-approved-sha256",
                                                   digest(approved.read_bytes())], code))
            two_hours = next(row["duration"] for row in json.loads(received.read_bytes())["rows"]
                             if row["id"] == "8")
            if len(report["different"]) != count:
                raise ValueError("wrong duration discrepancy roster")
            print(f"  {'PASS' if code == 0 else 'REJECT'}: two hours = {two_hours:,.1f} ms; "
                  f"{count} wrong rows (expected 7200000 ms)")

        left = write("orders.csv", b"left_id,key\norder-a,001\norder-b,1\n")
        right = write("customers.csv", b"right_id,key\ncustomer-a,001\ncustomer-b,1\n")
        flags = ["--left-sha256", digest(left.read_bytes()), "--right-sha256", digest(right.read_bytes()),
                 "--key", "key", "--null-token", "<NULL>", "--null-policy", "never"]
        good = b"left_id,right_id\norder-a,customer-a\norder-b,customer-b\n"
        generated = call("csv-join-pairs", [left, right, *flags], 0)
        if generated.replace(b"\r\n", b"\n") != good:
            raise ValueError("generated pairs do not match independent literal oracle")
        observed = write("delivered.csv", good)
        call("csv-join-review", [left, right, observed, *flags], 0)
        print("  PASS: 2 orders joined to their correct literal customer IDs")
        observed.write_bytes(b"left_id,right_id\norder-a,customer-b\norder-b,customer-a\n")
        call("csv-join-review", [left, right, observed, *flags], 1)
        print("  REJECT: same 2 rows, swapped customer IDs; row count alone misses it")
        invalid = flags.copy()
        invalid[1] = "0" * 64
        call("csv-join-review", [left, right, observed, *invalid], 2)
        print("  UNAVAILABLE: source digest mismatch; no acceptance without approved bytes")
        print("All 6 invocations behaved as expected; checked files were unchanged.")
    return 0


if __name__ == "__main__":
    raise SystemExit(run())
