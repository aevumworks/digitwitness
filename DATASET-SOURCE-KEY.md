# Identify exactly which local data a model run used

Directory names, configuration names and timestamps are not a complete
dataset identity. Two local copies can share the same names but contain
different records. A content-addressed identity is useful when choosing
a cached preprocessing result or documenting an evaluation run.

This offline CLI reads only an explicitly selected ordered file roster.
It hashes each file's exact bytes and includes its relative name, byte
length, the selected configuration/split, explicit loader identity,
and a caller-approved recipe SHA-256. Absolute root and modification
time do not form part of the key; they are used only for resolving the
selected files and best-effort change checks.

```json
{
  "loader": "my-jsonl-reader/1.0",
  "configuration": "demo",
  "split": "test",
  "recipe_sha256": "<SHA-256 of independently reviewed recipe>",
  "files": ["part.jsonl", "extra.jsonl"]
}
```

```sh
python -S -B dataset_source_key.py ./data approved.json --require-plan-sha256 APPROVED_SHA256
```

Keep the emitted key with the resulting dataset/model evaluation, and
use `--expected-key HASH` on an independent later source inspection.
Exit 0 means capture succeeded (and key matches if requested); 1 means
key mismatch; 2 means evidence unavailable. Define all relevant source
files, dependencies and options in the reviewed roster and recipe; this
tool cannot infer them. It checks identity, not the returned dataset
rows, recipe execution, or the correctness of a cache implementation.
It never creates caches, writes files or executes the loader. Use
stable trusted local inputs, not concurrently modified files;
file-stat checks do not provide atomic filesystem snapshots. Symlinks
and nonportable path spellings are outside this profile. The bounded
total source size is 1 GiB.

## Replay

```sh
python -S -B dataset_source_key_trial.py
python -S -B -m unittest test_dataset_source_key
```

36 actual fictional file snapshots: identical relative locations and
bytes after relocation or timestamp-only changes retain the key;
same-size content edits with the same timestamp, reordered inputs,
and changed split, configuration, loader or recipe each change it.
Restoring identical bytes restores the original key. All 36 cases
are deterministic and no external dataset API or real cache is involved.

[Recorded keys](dataset-source-key-observed.json).
