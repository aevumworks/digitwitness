"""Run a temporary, fictional SQLite restore comparison; no installation."""
from contextlib import closing
import json
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile


def run():
    with tempfile.TemporaryDirectory() as directory:
        root = Path(directory)
        original, dumped, backed = [root / n for n in ("original.db", "dump.db", "backup.db")]
        with closing(sqlite3.connect(original)) as source:
            source.execute("CREATE TABLE records(id INTEGER PRIMARY KEY, value)")
            source.executemany("INSERT INTO records VALUES(?,?)", enumerate(
                ["abc\0xyz", "abc", b"abc\0xyz", -0.0, 0.0, 9007199254740993,
                 1.0, None, ""]))
            source.commit()
            with closing(sqlite3.connect(dumped)) as target:
                target.executescript("\n".join(source.iterdump()))
            with closing(sqlite3.connect(backed)) as target:
                source.backup(target)

        def check(path):
            with closing(sqlite3.connect(path)) as db:
                integrity = db.execute("PRAGMA integrity_check").fetchone()[0]
            command = [sys.executable, "-S", "-B",
                       str(Path(__file__).with_name("sqlite_text_restore_receipt.py")),
                       str(original), str(path), "--table", "records", "--key", "id",
                       "--column", "value"]
            process = subprocess.run(command, capture_output=True, text=True, check=False)
            if process.returncode not in (0, 1) or integrity != "ok":
                raise RuntimeError("trial unavailable")
            return {"integrity_check": integrity, "status": process.returncode,
                    "receipt": json.loads(process.stdout)}

        output = {"sqlite": sqlite3.sqlite_version, "sql_dump": check(dumped),
                  "native_backup": check(backed)}
        with closing(sqlite3.connect(backed)) as target:
            target.execute("UPDATE records SET value=9007199254740992 WHERE id=5")
            target.commit()
        output["intentional_integer_change"] = check(backed)
        if (output["native_backup"]["status"] != 0
                or output["intentional_integer_change"]["status"] != 1
                or output["intentional_integer_change"]["receipt"]["changed_rows"] != 1):
            raise RuntimeError("positive or negative control failed")
        return output


if __name__ == "__main__":
    print(json.dumps(run(), indent=2, sort_keys=True))
