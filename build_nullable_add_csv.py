"""Build deterministic portable CSV addition application."""
import argparse
from pathlib import Path
from zipfile import ZipFile,ZipInfo,ZIP_STORED

def build(path):
    root=Path(__file__).resolve().parent
    files={n:(root/n).read_bytes() for n in ("nullable_add_csv.py","nullable_add_receipt.py")}
    files["__main__.py"]=b"from nullable_add_csv import main\nraise SystemExit(main())\n"
    with Path(path).open("xb") as f,ZipFile(f,"w") as z:
        for name,raw in sorted(files.items()):
            i=ZipInfo(name,date_time=(1980,1,1,0,0,0));i.compress_type=ZIP_STORED;i.create_system=3;i.external_attr=0o100644<<16
            z.writestr(i,raw)

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("output");build(p.parse_args().output)
