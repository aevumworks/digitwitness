"""Read-only selected SQLite AUTOINCREMENT history receipt, not a full DB audit."""
import argparse
from contextlib import closing
import hashlib
import json
from pathlib import Path
import re
import sqlite3
import struct

from sqlite_text_restore_receipt import ident

MAX_ROWS=100_000
# Ignore quoted literals, identifiers and comments before recognizing a keyword.
TOKENS=re.compile(r"""--[^\r\n]*|/\*.*?\*/|'(?:''|[^'])*'|"(?:""|[^"])*"|`(?:``|[^`])*`|\[[^\]]*\]|[A-Za-z_][A-Za-z0-9_]*|[^\s]""",re.S)


def capture(path,table,key):
    t,k=map(ident,(table,key))
    path=Path(path).resolve(strict=True)
    with closing(sqlite3.connect(path.as_uri()+"?mode=ro",uri=True)) as db:
        db.execute("PRAGMA query_only=ON")
        db.execute("PRAGMA trusted_schema=OFF")
        db.execute("BEGIN")
        tables=db.execute("PRAGMA main.table_list").fetchall()
        if not any(row[:3]==("main",table,"table") and row[4]==0 for row in tables):
            raise ValueError("ordinary rowid table required")
        sql=db.execute("SELECT sql FROM main.sqlite_schema WHERE type='table' AND name=?",(table,)).fetchone()
        if not sql or not isinstance(sql[0],str) or len(sql[0])>65536 or not any(x.group().upper()=="AUTOINCREMENT" for x in TOKENS.finditer(sql[0])):
            raise ValueError("explicit AUTOINCREMENT table required")
        pks=[r for r in db.execute(f"PRAGMA main.table_xinfo({t})") if r[5]]
        if len(pks)!=1 or pks[0][1]!=key or pks[0][2].upper()!="INTEGER" or pks[0][5]!=1:
            raise ValueError("single INTEGER primary key required")
        seq=db.execute("SELECT seq,typeof(seq) FROM main.sqlite_sequence WHERE name=? LIMIT 2",(table,)).fetchall()
        if len(seq)>1 or (seq and (seq[0][1]!="integer" or type(seq[0][0]) is not int or seq[0][0]<0)):
            raise ValueError("invalid or ambiguous allocator state")
        digest=hashlib.sha256();count=0;last=None
        for (value,) in db.execute(f"SELECT {k} FROM main.{t} ORDER BY {k} LIMIT ?",(MAX_ROWS+1,)):
            if type(value) is not int or count>=MAX_ROWS or (last is not None and value<=last):
                raise ValueError("bounded unique integer keys required")
            digest.update(struct.pack(">q",value));count+=1;last=value
        return {"schema":hashlib.sha256(sql[0].encode("utf-8")).hexdigest(),
                "keys":digest.hexdigest(),"rows":count,
                "sequence":None if not seq else seq[0][0]}


def review(a,b):
    checks={"same_table_schema":a["schema"]==b["schema"],"same_current_key_roster":a["keys"]==b["keys"] and a["rows"]==b["rows"],
            "same_allocator_history":a["sequence"]==b["sequence"]}
    return {**checks,"matches":all(checks.values()),"approved_rows":a["rows"],"restored_rows":b["rows"],
            "approved_sequence_present":a["sequence"] is not None,"restored_sequence_present":b["sequence"] is not None}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("approved",type=Path);p.add_argument("restored",type=Path)
    p.add_argument("--table",required=True);p.add_argument("--key",required=True);a=p.parse_args()
    try:r=review(capture(a.approved,a.table,a.key),capture(a.restored,a.table,a.key))
    except (OSError,ValueError,sqlite3.Error,TypeError):p.exit(2,"selected allocator evidence unavailable\n")
    print(json.dumps(r,sort_keys=True));return int(not r["matches"])


if __name__=="__main__":raise SystemExit(main())
