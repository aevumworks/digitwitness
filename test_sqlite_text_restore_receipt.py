from contextlib import closing
import sqlite3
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

    def test_kind_and_membership(self):
        self.assertEqual(compare({1: ("text", "x"), 2: ("null", "y")},
                                 {1: ("blob", "x"), 3: ("null", "y")}),
                         dict(expected_rows=2, received_rows=2, changed_rows=1,
                              missing_rows=1, extra_rows=1, matches=False))

    def test_refuse_nontext_and_unknown_columns(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "中文 space.db"
            with closing(sqlite3.connect(path)) as db:
                db.execute("CREATE TABLE records(id INTEGER PRIMARY KEY, value)")
                db.execute("INSERT INTO records VALUES(1, 42)")
                db.commit()
            for cols in (("records", "id", "value"), ("records", "id", "missing"),
                         ("records;SELECT", "id", "value")):
                with self.assertRaises(ValueError):
                    capture(path, *cols)


if __name__ == "__main__":
    unittest.main()
