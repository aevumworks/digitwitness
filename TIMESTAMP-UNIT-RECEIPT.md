# Lower timestamp precision requires an explicit signed rounding policy

Nanosecond timestamps can be exported in microseconds or milliseconds.
For negative epoch ticks, truncation toward zero and flooring differ:
-999 ns becomes 0 µs under truncation, but -1 µs under floor. A successful
write does not establish that an application's rounding convention or
exactness requirement was respected.

Native PyArrow 25.0.1 executes 24 actual local conversions: two target
units, two timezone declarations (naive/UTC), Arrow cast and Parquet
write/read, each with strict or explicitly permitted truncation. The
eight strict operations reject the artificial nondivisible inputs; eight
strict aligned controls all match the exact policy. Eight permitted operations produce 96 captured cells (including nulls):
all match signed truncation, 32 negative nondivisible cells disagree
with floor, and 64 nondivisible source cells cannot satisfy exact
conversion. Nulls and the tested zone declarations are preserved.
These are intentional conversion-policy controls, not a library defect.

```sh
python -B timestamp_unit_replay.py
python -O -S -B -m unittest test_timestamp_unit_receipt
python -S -B timestamp_unit_receipt.py approved.json observed.json --require-plan-sha256 APPROVED_PLAN_SHA256
```

The plan declares `source_unit`, `target_unit`, `zone` (null or UTC),
`policy` (exact, truncate, floor) and `rows` (unique `id` and canonical
decimal-string `tick`, or null). The observed projection declares
`unit`, `zone`, and the matching row roster. The offline receipt uses
exact integer arithmetic, reports input remainder IDs independently of
converted value matching, distinguishes missing/extra/null changes and
requires exact unit and zone. Exit 0 means applicable policy matched;
1 means a discrepancy or unrepresentable exact input; 2 unavailable or
invalid evidence. It checks declared fixed-width epoch tick projections,
not arbitrary timestamp strings, timezone conversions, file provenance,
or Parquet container validity. Use trusted captured data.
[Native observations](timestamp-unit-observed.json).

## Review two local Parquet files directly

With PyArrow 25.0.1 installed, no hand-built timestamp projection is
necessary. The native adapter reads bounded selected string ID and
timestamp columns from each trusted local file, capturing actual signed
integer ticks, zone and unit. Retain the approved source file digest and
a separate contract pin before conversion.

```json
{"source_sha256":"APPROVED_FILE_SHA256","id_column":"key","timestamp_column":"time","source_unit":"ns","target_unit":"us","zone":"UTC","policy":"truncate"}
```

```sh
python -B parquet_timestamp_unit_review.py approved.parquet received.parquet contract.json --require-contract-sha256 APPROVED_CONTRACT_SHA256
python -B try_parquet_timestamp_unit.py
```

The native trial creates temporary synthetic Parquet files, including
Chinese and space paths. Ten actual CLI controls distinguish matching
native truncation and reordered rows, changed rounding, unrepresentable
exact input, missing row, null change, zone change, wrong contract/source
pins and duplicate received IDs. The comparison reads source bytes once,
checks the digest before parsing, verifies the selected source type and
does not rewrite either file. It reports differing IDs and file digests,
not timestamp values. The profile is bounded to 32 MiB encoded and
declared decoded size, 10,000 rows, direct top-level string IDs and
timestamp columns, and trusted local artifacts. It is not a validator
for arbitrary hostile Parquet files. [Recorded CLI results](parquet-timestamp-unit-observed.json).
