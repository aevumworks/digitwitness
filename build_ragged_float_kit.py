"""Reproducible extract-and-run fixed-source list receipt kit."""
from pathlib import Path
import argparse
import zipfile

ROOT=Path(__file__).resolve().parent
FILES=('try_ragged_float.py','ragged_float_receipt.py','ragged_float_parquet.py','LICENSE')
FIXTURES=tuple(f'examples/ragged-float-demo/{name}.{ext}' for name in ('exact','repeated-sample','changed-sample','null-row','empty-row','missing-row') for ext in ('json','parquet'))+('examples/ragged-float-demo/approved.json','examples/ragged-float-demo/manifest.json')
README=b'''# Ragged Float64 list receipt\n\nExtract the ZIP into a new directory. Run:\n\n    python -S -B try_ragged_float.py\n\nExpected: one correct, five deliberately wrong deliveries; exit 1.\nThis default replays independently captured JSON and verifies the distributed file hashes.\nIt does not decode Parquet without PyArrow. With PyArrow installed, run:\n\n    python -B try_ragged_float.py --parquet\n\nBoth routes are read-only. Use ragged_float_receipt.py or ragged_float_parquet.py --help for your own approved/delivered files.\n'''


def build(destination):
    with zipfile.ZipFile(destination,'x',compression=zipfile.ZIP_STORED) as z:
        for name,value in sorted([(p,(ROOT/p).read_bytes()) for p in FILES+FIXTURES]+[('README.md',README)]):
            info=zipfile.ZipInfo(name,date_time=(1980,1,1,0,0,0));info.create_system=3;info.external_attr=0o100644<<16
            z.writestr(info,value)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('destination');build(p.parse_args().destination)
