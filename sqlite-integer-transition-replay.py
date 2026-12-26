"""Compare two native SQLite builds on the same invented integer update plans."""
import json
from pathlib import Path
import sqlite3
import subprocess
from tempfile import TemporaryDirectory

MIN,MAX=-(1<<63),(1<<63)-1
ROOT=Path(__file__).resolve().parent


def python_run(initial,deltas,strict):
    db=sqlite3.connect(":memory:")
    try:
        db.execute("CREATE TABLE t(v INTEGER NOT NULL)"+(" STRICT" if strict else ""))
        db.execute("INSERT INTO t VALUES (?)",(initial,))
        expected=initial;rows=[]
        for index,delta in enumerate(deltas):
            expected+=delta;accepted=True;changes=None
            try:
                changes=db.execute("UPDATE t SET v=v+?",(delta,)).rowcount
            except sqlite3.IntegrityError:
                accepted=False
            value,storage=db.execute("SELECT v,typeof(v) FROM t").fetchone()
            rows.append({"index":index,"expected":str(expected),"accepted":accepted,
                         "changes":changes,"storage":storage,"integer_value":str(int(value)),
                         "exact_integer_match":accepted and storage=="integer" and int(value)==expected})
            if not accepted:break
        return rows
    finally:
        db.close()


def replay():
    variants=[("inside",9007199254740993,[1,-1]),
              ("upper",MAX,[1,1,-1,-1]),("lower",MIN,[-1,-1,1,1])]
    rows=[]
    with TemporaryDirectory() as tmp:
        plan=Path(tmp)/"plan.json"
        for name,initial,deltas in variants:
            plan.write_text(json.dumps([str(initial),*map(str,deltas)]),encoding="utf-8")
            proc=subprocess.run(["node",str(ROOT/"sqlite-integer-transition-audit.mjs"),str(plan)],
                                capture_output=True,text=True,timeout=15)
            assert proc.returncode==(0 if name=="inside" else 1),proc.stderr
            observed=json.loads(proc.stdout)
            py={kind:python_run(initial,deltas,kind=="strict") for kind in ("loose","strict")}
            assert all(x["exact_integer_match"] for group in py.values() for x in group) if name=="inside" else all(not group[0]["exact_integer_match"] for group in py.values())
            rows.append({"name":name,"node":observed,"python":py})
    return {"python_sqlite":sqlite3.sqlite_version,"rows":rows}


if __name__=="__main__":
    print(json.dumps(replay(),indent=2))
