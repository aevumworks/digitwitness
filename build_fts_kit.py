"""Build the portable read-only audit and new-copy SQLite FTS5 rebuild CLI."""
from pathlib import Path
from zipfile import ZipFile,ZipInfo,ZIP_DEFLATED
ROOT=Path(__file__).parent
MAIN=b"""import sys
if len(sys.argv)<2 or sys.argv[1] not in ('audit','rebuild'):
    print('usage: python fts-kit.pyz {audit,rebuild} ...');raise SystemExit(2)
mode=sys.argv.pop(1)
if mode=='audit':
    from sqlite_fts_membership import main
else:
    from sqlite_fts_rebuild_copy import main
raise SystemExit(main())
"""
def build(path):
    files={"__main__.py":MAIN}
    for name in ("sqlite_fts_membership.py","sqlite_fts_rebuild_copy.py"):
        files[name]=(ROOT/name).read_bytes()
    with ZipFile(path,"w",compression=ZIP_DEFLATED,compresslevel=9) as z:
        for name,data in sorted(files.items()):
            info=ZipInfo(name,date_time=(2020,1,1,0,0,0));info.compress_type=ZIP_DEFLATED;z.writestr(info,data,compresslevel=9)
if __name__=="__main__":
    import sys
    build(Path(sys.argv[1]))
