from contextlib import closing
import sqlite3
import struct
import math
import hashlib
import subprocess
import sys
import json
import tempfile
import unittest
from pathlib import Path
from sqlite_text_restore_receipt import capture, compare


class NativeRestoration(unittest.TestCase):
    def test_native_dump_and_backup(self):
        with tempfile.TemporaryDirectory() as directory:
            src, dump, backup = [Path(directory) / n for n in ("src.db", "dump.db", "backup.db")]
            with closing(sqlite3.connect(src)) as source:
                source.execute("CREATE TABLE records(id INTEGER PRIMARY KEY, value)")
                source.executemany("INSERT INTO records VALUES(?,?)", enumerate(
                    ["abc\0xyz", "\0", "汉字\0后", "abc", "", b"abc\0xyz", None, "a'b"]))
                source.commit()
                with closing(sqlite3.connect(dump)) as target:
                    target.executescript("\n".join(source.iterdump()))
                    self.assertEqual(target.execute("PRAGMA integrity_check").fetchone(), ("ok",))
                with closing(sqlite3.connect(backup)) as target:
                    source.backup(target)
            # SQLite releases may improve dump quoting in future; this
            # exact runtime demonstration is recorded separately.
            base = capture(src, "records", "id", "value")
            bad = capture(dump, "records", "id", "value")
            restored = capture(backup, "records", "id", "value")
            self.assertTrue(compare(base, restored)["matches"])
            for k in (3, 4, 5, 6, 7):
                self.assertEqual(base[k], bad[k])
            self.assertIn(compare(base, bad)["changed_rows"], (0, 3))
            print("native", sqlite3.sqlite_version, compare(base, bad))

    def test_real_cli(self):
        with tempfile.TemporaryDirectory() as d:
            source, target = [Path(d) / name for name in ("approved.db", "restored.db")]
            for path, value in ((source, "x\0y"), (target, "x")):
                with closing(sqlite3.connect(path)) as db:
                    db.execute("CREATE TABLE records(id INTEGER PRIMARY KEY, value)")
                    db.execute("INSERT INTO records VALUES(1, ?)", (value,))
                    db.commit()
            command = [sys.executable, "-S", "-B", str(Path(__file__).with_name(
                "sqlite_text_restore_receipt.py")), str(source)]
            suffix = ["--table", "records", "--key", "id", "--column", "value"]
            before = source.read_bytes(), target.read_bytes()
            for path, status in ((source, 0), (target, 1), (Path(d) / "missing", 2)):
                run = subprocess.run(command + [str(path)] + suffix,
                                     capture_output=True, text=True)
                self.assertEqual(run.returncode, status)
                if status != 2:
                    self.assertEqual(json.loads(run.stdout)["changed_rows"], status)
            self.assertEqual(before, (source.read_bytes(), target.read_bytes()))

    def test_native_numeric_storage_classes(self):
        with tempfile.TemporaryDirectory() as d:
            path, dump, backup = [Path(d) / n for n in ("source.db", "dump.db", "copy.db")]
            vals = [0.0, -0.0, 1.0, math.nextafter(1.0, 2.0), 5e-324,
                    9223372036854775807, -9223372036854775808, 1, "1", b"1", None]
            with closing(sqlite3.connect(path)) as db:
                db.execute("CREATE TABLE records(id INTEGER PRIMARY KEY, value)")
                db.executemany("INSERT INTO records VALUES(?,?)", enumerate(vals))
                db.commit()
                observed = db.execute("SELECT id,typeof(value),value FROM records ORDER BY id").fetchall()
                with closing(sqlite3.connect(dump)) as restored:
                    restored.executescript("\n".join(db.iterdump()))
                    self.assertEqual(restored.execute("PRAGMA integrity_check").fetchone(), ("ok",))
                with closing(sqlite3.connect(backup)) as restored:
                    db.backup(restored)
            baseline = capture(path, "records", "id", "value")
            for uid, kind, value in observed:
                raw = (struct.pack(">d", value) if kind == "real" else
                       struct.pack(">q", value) if kind == "integer" else
                       value.encode() if kind == "text" else value or b"")
                self.assertEqual(baseline[uid], (kind, hashlib.sha256(raw).hexdigest()))
            self.assertTrue(compare(baseline, capture(backup, "records", "id", "value"))["matches"])
            self.assertNotEqual(baseline[2], baseline[7])  # REAL 1.0 vs INTEGER 1
            self.assertNotEqual(baseline[8], baseline[9])  # TEXT vs BLOB
            result = compare(baseline, capture(dump, "records", "id", "value"))
            print("numeric dump", sqlite3.sqlite_version, result)
            with closing(sqlite3.connect(backup)) as db:
                db.execute("UPDATE records SET value=1 WHERE id=2")
                db.commit()
            self.assertEqual(compare(baseline, capture(backup, "records", "id", "value"))["changed_rows"], 1)

    def test_install_free_trial(self):
        from try_sqlite_restore import run
        result = run()
        self.assertEqual(result["native_backup"]["status"], 0)
        self.assertEqual(result["intentional_integer_change"]["status"], 1)
        self.assertEqual(result["intentional_integer_change"]["receipt"]["changed_rows"], 1)

    def test_kind_and_membership(self):
        self.assertEqual(compare({1: ("text", "x"), 2: ("null", "y")},
                                 {1: ("blob", "x"), 3: ("null", "y")}),
                         dict(expected_rows=2, received_rows=2, changed_rows=1,
                              missing_rows=1, extra_rows=1, matches=False))

    def test_refuse_unknown_columns(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "中文 space.db"
            with closing(sqlite3.connect(path)) as db:
                db.execute("CREATE TABLE records(id INTEGER PRIMARY KEY, value)")
                db.execute("INSERT INTO records VALUES(1, 42)")
                db.commit()
            for cols in (("records", "id", "missing"),
                         ("records;SELECT", "id", "value")):
                with self.assertRaises(ValueError):
                    capture(path, *cols)


if __name__ == "__main__":
    unittest.main()
