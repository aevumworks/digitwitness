"""Build a deterministic, dependency-free zipapp of selected local receipts."""

import argparse
import hashlib
import io
from pathlib import Path
import zipfile

ROOT = Path(__file__).resolve().parent
FILES = (
    "data_kit.py","equal_width_binary64.py","duration_unit_receipt.py",
    "decimal_round_receipt.py","ordered_table_receipt.py","scalar_table_search.py",
    "csv_left_join_pairs.py","csv_left_join_review.py","left_join_pair_receipt.py",
    "hierarchical_csv_receipt.py","fixed_byte_roster.py","LICENSE",
)
ENTRY = b"from data_kit import main\nraise SystemExit(main())\n"


def build(source=ROOT):
    payload = io.BytesIO()
    files = {name: (source/name).read_bytes() for name in FILES}
    files["__main__.py"] = ENTRY
    with zipfile.ZipFile(payload, "w", compression=zipfile.ZIP_STORED) as z:
        for name, content in sorted(files.items()):
            info = zipfile.ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0))
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            z.writestr(info, content)
    return payload.getvalue()


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out",type=Path,required=True)
    args=parser.parse_args()
    try:
        payload=build()
        with args.out.open("xb") as stream:
            stream.write(payload)
    except OSError:
        parser.exit(2,"kit build unavailable; choose a new output path\n")
    print(f"{len(payload)} bytes sha256={hashlib.sha256(payload).hexdigest()}")
    return 0


if __name__=="__main__":
    raise SystemExit(main())
