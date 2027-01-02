# Verify that extended-year timestamps survive a Parquet handoff

The [exact index constructor](EXTENDED-YEAR-INDEX.md) protects against
silent scalar-boxing substitutions. A successful Parquet export still
does not prove that every original row arrived. This reader checks the
actual file against an independently approved ordered civil-time roster.

```json
{"offset_minutes":330,"rows":[{"id":"0001","fields":[10000,2,29,0,0,0,1]}]}
```

Use one exact offset per file. Create and separately pin the source plan
before exporting. The input file must have one string-typed `id` and
one timezone-aware `when` column in `timestamp[us]` format. Other
columns are not reviewed.

```sh
python -B extended_year_parquet.py approved.json delivered.parquet --approved-sha256 APPROVED_PLAN_DIGEST
```

The reader checks ordered IDs, actual Arrow microsecond integers (without
converting extended years to Python datetime), and the exact declared fixed
offset. It returns exit 0 for a match, 1 for a discrepancy, 2 for unavailable
evidence or an invalid plan. It does not print the IDs or timestamp values,
modify the delivered file, validate other columns, or guarantee general
Parquet/schema safety. It requires PyArrow; plan and metadata-declared
file/row budgets are enforced for trusted local input, not adversarial
archive isolation.

## Actual file replay

A pandas DataFrame built from the verified vector was written through
Arrow to Parquet. For each of three fixed offsets we generated seven
actual files: correct vector, scalar-boxed array, changed declared zone
with identical ticks, reversed rows, swapped tick ownership, missing row,
and wrong unit. Original civil-time source is independent of delivered
values. A row-group size of three exercised multiple groups.

| Actual library pair | Accepted correct files | Rejected defective files |
|---|---:|---:|
| pandas 2.2.3 / PyArrow 25.0.1 | 3/3 | 18/18 |
| pandas 3.0.6 / PyArrow 27.0.0 | 3/3 | 18/18 |

Across six scalar-boxed files, the ID roster, declared zone, microsecond
unit and row count matched, yet five of nine instants per file changed.
A same-count, same-unit file is not sufficient. All 42 independent CLI
checks preserve the delivered bytes.

[2.2.3/25.0.1 capture](extended-year-parquet-223-observed.json) ·
[3.0.6/27.0.0 capture](extended-year-parquet-306-observed.json)

```sh
python -S -B -m unittest test_extended_year_parquet -v
python -B extended_year_parquet_native.py
```

Scope: fixed offsets with canonical UTC or signed HH:MM, ordered unique
nonempty string IDs, exact civil fields within the previous Gregorian
profile, microseconds, no named-zone or DST conversions, no recovery once
the original roster is gone.
