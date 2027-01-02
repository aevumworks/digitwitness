"""Build the deterministic stdlib-only assignment producer and verifier."""
from pathlib import Path
from zipfile import ZipFile,ZipInfo,ZIP_DEFLATED
ROOT=Path(__file__).parent
MAIN=b"""import sys
if len(sys.argv)<2 or sys.argv[1] not in ('solve','check'):
    print('usage: python assignment-kit.pyz {solve,check} ...');raise SystemExit(2)
command=sys.argv.pop(1)
if command=='solve':
    from assignment_solver import main
else:
    from assignment_certificate import main
raise SystemExit(main())
"""
def build(output):
    files={"__main__.py":MAIN}
    for name in ("assignment_solver.py","assignment_certificate.py","maxflow_certificate.py","mincost_certificate.py"):
        files[name]=(ROOT/name).read_bytes()
    with ZipFile(output,"w",compression=ZIP_DEFLATED,compresslevel=9) as z:
        for name,data in sorted(files.items()):
            info=ZipInfo(name,date_time=(2020,1,1,0,0,0));info.compress_type=ZIP_DEFLATED
            z.writestr(info,data,compresslevel=9)
if __name__=="__main__":
    import sys
    build(Path(sys.argv[1]))
