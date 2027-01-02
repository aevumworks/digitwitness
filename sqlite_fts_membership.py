"""Read-only external-content FTS5 occurrence audit for an explicit local schema."""
import argparse,hashlib,json,sqlite3,os
from pathlib import Path
DOCS="CREATE TABLE docs(id INTEGER PRIMARY KEY,title TEXT NOT NULL,body TEXT NOT NULL)"
SEARCH="CREATE VIRTUAL TABLE search USING fts5(title,body,content='docs',content_rowid='id',tokenize='unicode61 remove_diacritics 2')"
REFERENCE="CREATE VIRTUAL TABLE search USING fts5(title,body,tokenize='unicode61 remove_diacritics 2')"
LIMIT=64*1024*1024
def digest(path):
    if not path.is_file() or not 1<=path.stat().st_size<=LIMIT:raise ValueError("database budget")
    h=hashlib.sha256()
    with path.open("rb") as f:
        for b in iter(lambda:f.read(65536),b""):h.update(b)
    return h.hexdigest()

def vocabulary(c):
    c.execute("CREATE VIRTUAL TABLE temp.vocab USING fts5vocab(main,search,instance)")
    rows=c.execute("SELECT term,doc,col,offset FROM temp.vocab LIMIT 100001").fetchall()
    if len(rows)>100000:raise ValueError("occurrence budget")
    if any(type(t) is not str or type(d) is not int or col not in ("title","body") or type(pos) is not int for t,d,col,pos in rows):
        raise ValueError("unsupported vocabulary")
    if len(set(rows))!=len(rows):raise ValueError("duplicate occurrence")
    return set(rows)

def audit(path,pin):
    p=Path(path).resolve(strict=True)
    def standalone():
        return not any(os.path.lexists(str(p)+suffix) for suffix in ("-wal","-shm","-journal"))
    if not standalone() or digest(p)!=pin:raise ValueError("database pin or sidecar")
    # Fixed schema only; no inferred tokenizer or arbitrary SQL.
    actual=sqlite3.connect(p.as_uri()+"?mode=ro",uri=True);ref=sqlite3.connect(":memory:")
    try:
        actual.execute("BEGIN")
        schema=dict(actual.execute("SELECT name,sql FROM sqlite_schema WHERE name IN ('docs','search')"))
        if schema!={"docs":DOCS,"search":SEARCH}:raise ValueError("unsupported schema")
        docs=actual.execute("SELECT id,title,body FROM docs ORDER BY id LIMIT 4097").fetchall()
        if len(docs)>4096 or any(type(i) is not int or type(t) is not str or type(b) is not str for i,t,b in docs):
            raise ValueError("document roster")
        if sum(len(t.encode())+len(b.encode()) for _,t,b in docs)>8*1024*1024:raise ValueError("text budget")
        # Rebuild an independent in-memory index with identical tokenizer contract.
        ref.execute(REFERENCE);ref.executemany("INSERT INTO search(rowid,title,body) VALUES(?,?,?)",docs)
        wanted=vocabulary(ref);observed=vocabulary(actual)
        missing=wanted-observed;extra=observed-wanted
        result=dict(accepted=not missing and not extra,documents=len(docs),expected_occurrences=len(wanted),
                    observed_occurrences=len(observed),missing_count=len(missing),unexpected_count=len(extra),
                    affected_rows=sorted({d for _,d,_,_ in missing|extra}))
    finally:
        actual.rollback();actual.close();ref.close()
    if not standalone() or digest(p)!=pin:raise ValueError("database changed during audit")
    return result

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("database",type=Path);p.add_argument("--sha256",required=True);a=p.parse_args()
    try:r=audit(a.database,a.sha256)
    except (ValueError,OSError,sqlite3.Error,TypeError):
        print(json.dumps({"accepted":False,"error":"unsupported or unavailable evidence"}));return 2
    print(json.dumps(r));return int(not r["accepted"])
if __name__=="__main__":raise SystemExit(main())
