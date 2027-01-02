# Rebuild a stale external-content FTS5 index in a new verified copy

The [read-only membership audit](SQLITE-FTS-MEMBERSHIP.md) detects stale normalized term positions even when ordinary row counts and physical integrity checks match. This companion creates a private staging copy of the pinned source database, uses SQLite's native FTS5 rebuild operation there, then checks literal document rows, exact schema SQL, user_version and application_id, physical integrity and independently rebuilt term membership. It creates the requested output only after those checks pass, using a hard link that refuses an existing destination. It never modifies the original.

```sh
python -S -B sqlite_fts_rebuild_copy.py approved-source.db rebuilt-copy.db --sha256 APPROVED_SOURCE_SHA256
# Use the new_sha256 from the receipt to independently inspect the new copy.
python -S -B sqlite_fts_membership.py rebuilt-copy.db --sha256 NEW_SHA256_FROM_RECEIPT
```

Only the explicit fixed external-content FTS5 schema from the membership tool (docs, search and four FTS shadow tables), no other schema objects, trusted stable local standalone DB without WAL/journal sidecars, supported hard-link filesystem, bounded 64 MiB input and content/occurrence limits. It does not infer missing application data, repair general database corruption, install triggers, replace a live DB, check rank behavior or validate an arbitrary archive. The application still must maintain index synchronization. No opaque database pages or general metadata equivalence claimed. Preserve the original independently.

Actual SQLite 3.46.1 and 3.55.0: 16 disposable native CLI calls per version, 12 new accepted copies each, 8 of the source indexes per version were stale. All 24 new copies passed independent audit and preserved literal docs/schema; 8 rejected calls (wrong pin, existing destination, sidecar, extra table) produced no new file and retained existing bytes. Source SHA unchanged throughout. Four extra controls check same-path refusal, sidecar, exact logical copy and extra table. Reproduce with `python -S -B sqlite_fts_rebuild_native.py` and `python -S -B -m unittest sqlite_fts_rebuild_checks sqlite_fts_membership_checks` on Python with FTS5 support. No external or user database used.
