"""Rebuild a fixed-schema external-content FTS5 index in a verified new DB copy."""
import argparse,json,os,shutil,sqlite3,tempfile
from pathlib import Path
from sqlite_fts_membership import audit,digest

NAMES={"docs","search","search_data","search_idx","search_docsize","search_config"}
def standalone(p):
    return not any(os.path.lexists(str(p)+suffix) for suffix in ("-wal","-shm","-journal"))

def snapshot(p):
    p=Path(p).resolve(strict=True)
    if not standalone(p):raise ValueError("database sidecar")
    c=sqlite3.connect(p.as_uri()+"?mode=ro",uri=True)
    try:
        c.execute("BEGIN")
        schema=c.execute("SELECT name,type,sql FROM sqlite_schema ORDER BY name").fetchall()
        if {r[0] for r in schema}!=NAMES:raise ValueError("only fixed schema without extra objects supported")
        docs=c.execute("SELECT id,title,body FROM docs ORDER BY id LIMIT 4097").fetchall()
        if len(docs)>4096 or any(type(i) is not int or type(t) is not str or type(b) is not str for i,t,b in docs):
            raise ValueError("document roster")
        if sum(len(t.encode())+len(b.encode()) for _,t,b in docs)>8*1024*1024:raise ValueError("text budget")
        if c.execute("PRAGMA integrity_check").fetchall()!=[("ok",)]:raise ValueError("physical integrity")
        return dict(schema=schema,docs=docs,user_version=c.execute("PRAGMA user_version").fetchone()[0],
                    application_id=c.execute("PRAGMA application_id").fetchone()[0])
    finally:c.rollback();c.close()

def rebuild(source,dest,pin):
    src=Path(source).resolve(strict=True);dest=Path(dest)
    # Python 3.10 TemporaryDirectory may return a relative path if dir is relative.
    dest=dest.parent.resolve(strict=True)/dest.name
    if os.path.lexists(dest) or not standalone(dest):raise ValueError("destination exists or has sidecar")
    old=audit(src,pin);before=snapshot(src)
    with tempfile.TemporaryDirectory(dir=dest.parent,prefix=".fts-rebuild-") as td:
        stage=Path(td)/"copy.db"
        shutil.copyfile(src,stage)
        if digest(stage)!=pin or digest(src)!=pin or not standalone(src):raise ValueError("source drift")
        con=sqlite3.connect(stage)
        try:
            con.execute("BEGIN IMMEDIATE")
            con.execute("INSERT INTO search(search) VALUES('rebuild')")
            con.commit()
        finally:con.close()
        newpin=digest(stage);after=snapshot(stage)
        if before!=after:raise ValueError("content or schema changed")
        fresh=audit(stage,newpin)
        if not fresh["accepted"] or digest(src)!=pin or not standalone(src):raise ValueError("rebuild acceptance failed")
        if not standalone(dest):raise ValueError("destination sidecar")
        os.link(stage,dest)
    return dict(accepted=True,original_index_matched=old["accepted"],documents=fresh["documents"],new_sha256=newpin,
                content_and_schema_preserved=True,source_unchanged=True)

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("source",type=Path);p.add_argument("destination",type=Path);p.add_argument("--sha256",required=True);a=p.parse_args()
    try:r=rebuild(a.source,a.destination,a.sha256)
    except (ValueError,OSError,sqlite3.Error,TypeError):
        print(json.dumps({"accepted":False,"error":"unsupported or rejected copy"}));return 2
    print(json.dumps(r));return 0
if __name__=="__main__":raise SystemExit(main())
