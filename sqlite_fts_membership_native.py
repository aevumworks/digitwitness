"""Real SQLite external-content index consistency experiment with fictional text."""
import json,sqlite3,tempfile
from pathlib import Path
from sqlite_fts_membership import DOCS,SEARCH,audit,digest

BASE=[(1,"Cafe\u0301 Alpha","one two one"),(2,"月亮 beta","three four"),(3,"gamma",""),(4,"same","a b")]
def create(path,case):
    c=sqlite3.connect(path)
    try:
        c.execute(DOCS);c.execute(SEARCH)
        c.executemany("INSERT INTO docs VALUES(?,?,?)",BASE)
        if case!="never-indexed":c.execute("INSERT INTO search(search) VALUES('rebuild')")
        if case=="changed-title":c.execute("UPDATE docs SET title='Different' WHERE id=1")
        if case=="reordered":c.execute("UPDATE docs SET body='one one two' WHERE id=1")
        if case=="changed-column":c.execute("UPDATE docs SET title=body,body=title WHERE id=2")
        if case=="deleted":c.execute("DELETE FROM docs WHERE id=2")
        if case=="inserted":c.execute("INSERT INTO docs VALUES(5,'new document','delta')")
        if case=="moved-id":c.execute("UPDATE docs SET id=9 WHERE id=2")
        if case=="same-normalized":c.execute("UPDATE docs SET title='CAFÉ ALPHA' WHERE id=1")
        if case=="empty-insert":c.execute("INSERT INTO docs VALUES(5,'','')")
        if case=="repaired":
            c.execute("UPDATE docs SET title='new' WHERE id=1")
            c.execute("INSERT INTO search(search) VALUES('rebuild')")
        if case=="same-count-swap":
            c.execute("UPDATE docs SET body=CASE id WHEN 1 THEN 'three four' ELSE 'one two one' END WHERE id IN (1,2)")
        c.commit()
        counts=[c.execute("SELECT count(*) FROM "+t).fetchone()[0] for t in ("docs","search")]
        integrity=c.execute("PRAGMA integrity_check").fetchone()[0]
        return counts,integrity
    finally:c.close()
def run():
    cases=("baseline","never-indexed","changed-title","reordered","changed-column","deleted","inserted","moved-id","same-normalized","empty-insert","repaired","same-count-swap")
    rows=[]
    with tempfile.TemporaryDirectory() as td:
        for name in cases:
            p=Path(td)/(name+".db");counts,integrity=create(p,name)
            pin=digest(p);r=audit(p,pin);assert digest(p)==pin
            assert r["accepted"]==(name in ("baseline","same-normalized","empty-insert","repaired")),(name,r)
            assert counts[0]==counts[1] and integrity=="ok",(name,counts,integrity)
            rows.append(dict(case=name,counts=counts,integrity=integrity,report=r))
    return dict(sqlite=sqlite3.sqlite_version,observations=rows)
if __name__=="__main__":print(json.dumps(run(),sort_keys=True,separators=(",",":")))
