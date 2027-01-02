"""Build a deterministic dependency-free certified square assignment zipapp."""
from pathlib import Path
from zipfile import ZipFile,ZipInfo,ZIP_DEFLATED
ROOT=Path(__file__).parent
def build(output):
    names=["square_assignment_csv.py","square_assignment_exact.py","assignment_solver.py",
           "assignment_certificate.py","maxflow_certificate.py","mincost_certificate.py"]
    files={name:(ROOT/name).read_bytes() for name in names}
    files["__main__.py"]=b"from square_assignment_csv import main\nraise SystemExit(main())\n"
    with ZipFile(output,"w",compression=ZIP_DEFLATED,compresslevel=9) as z:
        for name,data in sorted(files.items()):
            info=ZipInfo(name,date_time=(2020,1,1,0,0,0));info.compress_type=ZIP_DEFLATED;z.writestr(info,data,compresslevel=9)
if __name__=="__main__":
    import sys
    build(Path(sys.argv[1]))
