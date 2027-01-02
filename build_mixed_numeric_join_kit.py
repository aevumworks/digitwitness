"""Build the portable exact mixed-key teaching and delivery kit."""
import hashlib
import io
from pathlib import Path
import sys
import zipfile

ROOT=Path(__file__).resolve().parent


def build():
    base=ROOT/"mixed-numeric-join-demo"
    plan=(base/"approved.json").read_bytes()
    pin=hashlib.sha256(plan).hexdigest()
    readme=f"""# Exact mixed numeric source-pair demo

All inputs are fictional; the mismatching native output was captured from a
real pandas 2.2.3 merge. Python 3.10+ standard library only, no pandas required.
The right input keys use canonical binary64 hexadecimal strings (already
represented values, not a way to recover previously rounded identifiers).
The left input keys are signed int64 integers.

Run from the extracted directory:

1. Review the actual wrong native pairs (exit 1):

    python -I -S mixed_numeric_join.py approved.json native-pairs.json --plan-sha256 {pin}

2. Produce a new exact pair file (exit 0):

    python -S mixed_numeric_join_stage.py approved.json new-pairs.json --plan-sha256 {pin}

3. Independently review the new file (exit 0):

    python -I -S mixed_numeric_join.py approved.json new-pairs.json --plan-sha256 {pin}

4. Repeat step 2 (exit 2, refuses to overwrite). The intended roster is
   L-0001/R-0001, L-0002/unmatched, L-0003/R-0002.

The same numerical key at the binary64 boundary must not cause the distinct
integer 9007199254740993 to attach to R-0001. The producer stages output,
compares against the rational-key receipt, and uses an exclusive hard link.
The source and existing outputs are never overwritten. Use a controlled
filesystem supporting hard links. This is a bounded exact key join, not a
general pandas replacement or arbitrary float tolerance policy. To use your
own plan, capture its approved digest independently before conversion.
"""
    files={"approved.json":plan,"native-pairs.json":(base/"native-pairs.json").read_bytes(),
           "README.md":readme.encode(), "LICENSE":(ROOT/"LICENSE").read_bytes()}
    for name in ("mixed_numeric_join.py","mixed_numeric_join_stage.py"):
        files[name]=(ROOT/name).read_bytes()
    stream=io.BytesIO()
    with zipfile.ZipFile(stream,"w",compression=zipfile.ZIP_DEFLATED,compresslevel=9) as z:
        for name,raw in sorted(files.items()):
            info=zipfile.ZipInfo(name,date_time=(1980,1,1,0,0,0))
            info.create_system=3;info.external_attr=0o100644<<16
            info.compress_type=zipfile.ZIP_DEFLATED
            z.writestr(info,raw,compresslevel=9)
    return stream.getvalue()


if __name__=="__main__":
    with Path(sys.argv[1]).open("xb") as f:
        f.write(build())
