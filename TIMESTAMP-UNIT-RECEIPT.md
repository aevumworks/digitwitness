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
