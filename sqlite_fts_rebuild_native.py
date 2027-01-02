"""Actual SQLite new-copy rebuild and independently checked delivery on disposable databases."""
import json,sqlite3,sys,subprocess,tempfile
from pathlib import Path
from sqlite_fts_membership import audit,digest
from sqlite_fts_membership_native import create
from sqlite_fts_rebuild_copy import snapshot

def run():
    cases=("baseline","never-indexed","changed-title","reordered","changed-column","deleted","inserted","moved-id","same-normalized","empty-insert","repaired","same-count-swap")
    rows=[]
    with tempfile.TemporaryDirectory() as td:
        d=Path(td)
        def check(name,src,*,wanted=0,source_pin=None,existing=False):
            pin=digest(src);dest=d/(name+"-out.db")
            if existing:dest.write_bytes(b"previous")
            r=subprocess.run([sys.executable,"-S","-B","sqlite_fts_rebuild_copy.py",str(src),str(dest),"--sha256",source_pin or pin],capture_output=True,text=True)
            assert r.returncode==wanted,(name,r.stdout,r.stderr)
            if wanted==0:
                result=json.loads(r.stdout)
                assert result["accepted"] and audit(dest,result["new_sha256"])["accepted"]
                assert snapshot(src)==snapshot(dest)
                old=result["original_index_matched"]
            else:
                old=None
                assert dest.read_bytes()==b"previous" if existing else not dest.exists()
            assert digest(src)==pin
            rows.append(dict(case=name,exit=r.returncode,old_matched=old,new_created=wanted==0,source_unchanged=True,existing_preserved=existing))
        for case in cases:
            src=d/(case+".db");create(src,case);check(case,src)
        src=d/"baseline.db"
        check("stale-pin",src,wanted=2,source_pin="0"*64);check("existing",src,wanted=2,existing=True)
        (Path(str(src)+"-wal")).write_bytes(b"")
        check("sidecar",src,wanted=2);Path(str(src)+"-wal").unlink()
        extra=d/"extra.db";create(extra,"baseline");c=sqlite3.connect(extra);c.execute("CREATE TABLE extra(x)");c.commit();c.close()
        check("unsupported-extra-table",extra,wanted=2)
    return dict(sqlite=sqlite3.sqlite_version,observations=rows)
if __name__=="__main__":print(json.dumps(run(),sort_keys=True,separators=(",",":")))
