"""Native SQLite replay: intended NaN, NULL, infinities and finite values."""
from contextlib import closing
import json
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory

from sqlite_float_class_receipt import compare,classify

VALUES={"null":None,"nan":float("nan"),"posinf":float("inf"),"neginf":float("-inf"),
        "number":3.25,"negzero":-0.0,"poszero":0.0}
PLAN={"null":"null","nan":"nan","posinf":"positive_infinity","neginf":"negative_infinity",
      "number":"finite_real","negzero":"negative_zero_real","poszero":"positive_zero_real"}


def replay():
    with TemporaryDirectory(prefix="sqlite-float-") as td:
        path=Path(td)/"values.db"
        with closing(sqlite3.connect(path)) as db:
            db.execute("CREATE TABLE t(id TEXT PRIMARY KEY, value REAL) STRICT")
            db.executemany("INSERT INTO t VALUES (?,?)",VALUES.items())
            seen=[{"id":k,"type":t,"class":classify(t,v),"json":j}
                  for k,t,v,j in db.execute("SELECT id,typeof(value),value,json_object('value',value) FROM t ORDER BY id")]
            aggregate=list(db.execute("SELECT count(*),count(value),sum(value),total(value),avg(value) FROM t WHERE id IN ('posinf','neginf')").fetchone())
            # Allows intentional NULL, but binding NaN also arrives as NULL.
            db.execute("CREATE TABLE guarded(id TEXT PRIMARY KEY, value REAL CHECK(value IS NULL OR (value>=-1e308 AND value<=1e308))) STRICT")
            guard={}
            for k,v in VALUES.items():
                try:db.execute("INSERT INTO guarded VALUES (?,?)",(k,v))
                except sqlite3.IntegrityError:guard[k]="rejected"
                else:
                    t,z=db.execute("SELECT typeof(value),value FROM guarded WHERE id=?",(k,)).fetchone()
                    guard[k]=classify(t,z)
            db.commit()
        before=path.read_bytes()
        result=compare(path,PLAN,"t","id","value")
        assert before==path.read_bytes()
        return {"sqlite":sqlite3.sqlite_version,"stored":seen,"receipt":result,
                "opposing_infinities_aggregate":aggregate,"finite_or_null_guard":guard}


if __name__=="__main__":print(json.dumps(replay(),indent=2,sort_keys=True))
