# Verify SQLite external-content FTS5 index membership

SQLite's external-content FTS5 table can expose the source table's current row count even when its search occurrences were not synchronized. This is a documented application responsibility, not a new SQLite defect.

Actual Python SQLite 3.46.1 and 3.55.0, 12 fictional database cases each: all 24 pass PRAGMA integrity_check and content-count equality. Eight per version nevertheless have stale or missing term/document/column/position tuples compared with a fresh independent in-memory index from the current content. The controls cover initial empty index, missing insert/delete, changed title, swapped column, position-only edits, moved row ID, and same-count text swap. Four per version match, including rebuilt index, same normalized tokens and empty new row. The last two illustrate what this check does **not** promise: it measures normalized indexed occurrences, not exact source text identity or whether every row has a searchable token.

The receiver is deliberately narrow: trusted, stable standalone local DB, no WAL/journal sidecars; exact application schema (see DOCS and SEARCH in sqlite_fts_membership.py), title/body, external content docs with integer id, unicode61 remove_diacritics 2, full detail. Exact schema string required to avoid guessing tokenizer behavior. Source size and content/occurrence budgets; input SHA-256 before and after. Uses read-only main database and TEMP fts5vocab, independently indexes content in memory; returns only counts and affected row IDs. It does not repair the DB, validate search ranking, compare approved text versions, validate arbitrary FTS5 schemas or sandbox untrusted DB files.

```sh
python -S -B sqlite_fts_membership.py your-stable-copy.db --sha256 APPROVED_FILE_SHA256
python -S -B sqlite_fts_membership_native.py
```

The second command generates its own fixtures, no existing database needed. Exit 0 acceptance, 1 indexed membership difference, 2 unavailable/unsupported evidence. FTS5 must be compiled into the installed Python SQLite. The two native observed versions are in sqlite-fts-346-observed.json and sqlite-fts-355-observed.json; four independent offline/SQLite controls cover position mismatch, normalized equality, wrong pin/sidecar, and unsupported schema.
