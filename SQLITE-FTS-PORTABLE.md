# A portable local search-index check and rebuild demo

Try a real, intentionally stale but physically valid SQLite database. The content table has four fictional documents, and both indexes expose 13 occurrences, yet phrase searches point to the wrong document IDs.

Download these two independently pinned files in an empty folder:

- [fts-kit.pyz](fts-kit-demo/fts-kit.pyz), 3,597 bytes, SHA-256 `137559e5422ab10dcf1afc85452d1bf622c6673c9cc974c9d1b360ba813761f2`
- [stale.db](fts-kit-demo/stale.db), 24,576 bytes, SHA-256 `acc2ba0e0f1912f8deeee20b65cde333e4a57889994df4cbeefa69ce3c40098d`

Use Python 3.10+ with its SQLite FTS5 module enabled; no dependency installation:

```sh
python -I -S fts-kit.pyz audit stale.db --sha256 acc2ba0e0f1912f8deeee20b65cde333e4a57889994df4cbeefa69ce3c40098d
python -I -S fts-kit.pyz rebuild stale.db repaired.db --sha256 acc2ba0e0f1912f8deeee20b65cde333e4a57889994df4cbeefa69ce3c40098d
python -I -S fts-kit.pyz audit repaired.db --sha256 NEW_SHA256_FROM_REBUILD
```

The first exits 1 with 5 missing and 5 unexpected occurrences, affected rows 1 and 2; the second generates a **new** verified copy and prints its SHA-256. Use that actual digest in the third command, which exits 0. The digest of a rebuilt database can vary between native SQLite versions.

Actual independent phrase queries before and after:

| Phrase | stale index | rebuilt index |
| --- | ---: | ---: |
| three four | 2 | 1 |
| one two | 1 | 2 |

This was checked on the exact pinned input with SQLite 3.46.1 and 3.55.0, using separate read-only queries, and the original file never changes. Six CLI calls per version cover all three valid/rejected workflow steps, existing or same destination refusal and wrong source pin. The underlying [audit](SQLITE-FTS-MEMBERSHIP.md) and [rebuild](SQLITE-FTS-REBUILD-COPY.md) are deliberately restricted to the exact external-content title/body schema, stable standalone trusted databases, fixed unicode61 tokenizer, and exclusive new-file publication. This is not a generic self-hosted app repair, and it does not diagnose production databases without that schema. No actual user archive was used.

Build the kit from repository source using `python -S build_fts_kit.py fts-kit-demo/fts-kit.pyz`. 

Compatibility correction: Python 3.10 can return a relative temporary directory for a relative destination; the copy now resolves the destination parent before staging and the read-only SQLite URI is always absolute. The previous archive refused the relative-path demo safely on CPython 3.10.22. The current archive was exercised using that exact official CPython build with SQLite 3.46.1, as well as local 3.12 and the system SQLite runtime.
