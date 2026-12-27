"""Independent native Python SQLite replay of approved join-pair membership."""
import json
from pathlib import Path
import sqlite3
import subprocess
import sys
from tempfile import TemporaryDirectory
from contextlib import closing
import hashlib

ROOT=Path(__file__).resolve().parent
APPROVED=[["l1","r1"],["l3","r3"]]
LEFT=[("l1","A"),("l2","B "),("l3","C")]
RIGHT=[("r1","a"),("r2","B"),("r3","C")]
CASES={
    "left_equality":"l JOIN r ON l.code=r.code",
    "right_equality":"l JOIN r ON r.code=l.code",
    "left_using":"l JOIN r USING(code)",
    "right_using":"r JOIN l USING(code)",
    "explicit_nocase":"r JOIN l ON r.code COLLATE NOCASE=l.code",
    "explicit_rtrim":"l JOIN r ON l.code COLLATE RTRIM=r.code",
    "explicit_binary":"l JOIN r ON l.code COLLATE BINARY=r.code",
}


def replay():
    frozen=json.loads((ROOT/"observed-sqlite-join-pairs.json").read_text(encoding="utf8"))
    assert frozen["approved"]==APPROVED
    with closing(sqlite3.connect(":memory:")) as db,TemporaryDirectory() as tmp:
        db.executescript("CREATE TABLE l(row_id TEXT PRIMARY KEY, code TEXT COLLATE NOCASE);"
                         "CREATE TABLE r(row_id TEXT PRIMARY KEY, code TEXT COLLATE RTRIM);")
        db.executemany("INSERT INTO l VALUES(?,?)",LEFT)
        db.executemany("INSERT INTO r VALUES(?,?)",RIGHT)
        a=Path(tmp)/"approved.json";b=Path(tmp)/"observed.json"
        a.write_text(json.dumps(APPROVED),encoding="utf8")
        pin=hashlib.sha256(a.read_bytes()).hexdigest()
        for name,expr in CASES.items():
            pairs=[list(row) for row in db.execute("SELECT l.row_id,r.row_id FROM "+expr+" ORDER BY l.row_id,r.row_id")]
            expected=frozen["outputs"][name]
            assert pairs==expected["pairs"],name
            b.write_text(json.dumps(pairs),encoding="utf8")
            r=subprocess.run(["node",str(ROOT/"sqlite-join-pair-receipt.mjs"),str(a),str(b),
                              "--require-approved-sha256",pin],capture_output=True,timeout=15)
            assert r.returncode==int(not expected["receipt"]["matches"]),r.stderr
            assert json.loads(r.stdout)=={**expected["receipt"],"approvedSha256":pin,
                                          "observedSha256":hashlib.sha256(b.read_bytes()).hexdigest()}
    print(f"Native Python SQLite {sqlite3.sqlite_version}: seven joins match independent Node observations and CLI verdicts")


if __name__=="__main__":replay()
