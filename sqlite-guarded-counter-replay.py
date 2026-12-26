"""Native signed-counter guard replay, including two-connection writer contention."""
from contextlib import closing
import json
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory

MIN,MAX=-(1<<63),(1<<63)-1
POOL=[MIN,MIN+1,-9007199254740993,-1,0,1,9007199254740993,MAX-1,MAX]
GUARD=Path(__file__).with_name("sqlite-guarded-counter.sql").read_text(encoding="utf-8")


def matrix():
    accepted=rejected=controls=checked=0
    with closing(sqlite3.connect(":memory:")) as db:
        for mode in (""," STRICT"):
            db.executescript("DROP TABLE IF EXISTS t;CREATE TABLE t(id INTEGER PRIMARY KEY,v INTEGER NOT NULL)"+mode)
            for start in POOL:
                for delta in POOL:
                    db.execute("DELETE FROM t")
                    db.execute("INSERT INTO t VALUES(1,?)",(start,))
                    intended=start+delta
                    safe=MIN<=intended<=MAX
                    rows=db.execute(GUARD,{"delta":delta}).fetchall()
                    saved=db.execute("SELECT v,typeof(v) FROM t").fetchone()
                    assert rows==([(intended,"integer")] if safe else [])
                    assert saved==(intended if safe else start,"integer")
                    accepted+=int(safe);rejected+=int(not safe);checked+=1
            db.execute("DELETE FROM t");db.execute("INSERT INTO t VALUES(1,10)")
            for delta in (1.0,.5,"1",None):
                assert db.execute(GUARD,{"delta":delta}).fetchall()==[]
                assert db.execute("SELECT v,typeof(v) FROM t").fetchone()==(10,"integer")
                controls+=1
            db.execute("DELETE FROM t")
            assert db.execute(GUARD,{"delta":1}).fetchall()==[]
            controls+=1
            if not mode:
                db.execute("INSERT INTO t VALUES(1,1.5)")
                assert db.execute(GUARD,{"delta":1}).fetchall()==[]
                assert db.execute("SELECT v,typeof(v) FROM t").fetchone()==(1.5,"real")
                controls+=1
    return {"sqlite":sqlite3.sqlite_version,"cases":checked,"accepted":accepted,
            "rejected":rejected,"other_controls":controls}


def contention():
    results=[]
    with TemporaryDirectory() as tmp:
        for mode in (""," STRICT"):
            for start,delta in ((MAX-1,1),(MIN+1,-1)):
                path=Path(tmp)/f"fixture-{len(results)}.sqlite"
                with closing(sqlite3.connect(path,isolation_level=None,timeout=0)) as a, \
                     closing(sqlite3.connect(path,isolation_level=None,timeout=0)) as b:
                    a.execute("CREATE TABLE t(id INTEGER PRIMARY KEY,v INTEGER NOT NULL)"+mode)
                    a.execute("INSERT INTO t VALUES(1,?)",(start,))
                    a.execute("BEGIN IMMEDIATE")
                    assert a.execute(GUARD,{"delta":delta}).fetchall()==[(start+delta,"integer")]
                    try:
                        b.execute(GUARD,{"delta":delta}).fetchall()
                        raise AssertionError("second connection wrote while first held lock")
                    except sqlite3.OperationalError as exc:
                        if getattr(exc,"sqlite_errorcode",None)!=5:raise
                    a.execute("COMMIT")
                    result=b.execute(GUARD,{"delta":delta}).fetchall()
                    assert result==[]
                    assert b.execute("SELECT v,typeof(v) FROM t").fetchone()==(start+delta,"integer")
                    results.append({"strict":bool(mode),"delta":delta,"first_returned":1,
                                    "second_while_locked":"SQLITE_BUSY","second_after_commit":len(result),
                                    "stored":str(start+delta)})
    return results


if __name__=="__main__":
    print(json.dumps({"matrix":matrix(),"two_connections":contention()},indent=2))
