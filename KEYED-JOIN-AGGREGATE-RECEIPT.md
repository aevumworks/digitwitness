# Verify join-derived group totals without producing the join

A delivery with the correct global row count and grand sum can still
assign those totals to the wrong business key. Separately, repeated
right-hand keys can make a logical join vastly larger than its inputs.
This receipt checks an explicit, independently approved group contract
without generating joined row pairs.

Supported SQL intent (exact text equality, ordinary NULL semantics):

```sql
SELECT a.k, COUNT(*), COUNT(a.amount), SUM(a.amount)
FROM a LEFT JOIN b ON a.k=b.k GROUP BY a.k
```

The source plan is a JSON object with left key/amount pairs and a right
key roster. Text keys or null; amounts are nullable int32. For example:

```json
{"left":[["A",4],["B",9],[null,null]],"right":["A","A","B",null,null]}
```

Observed rows are `[key, joined_row_count, nonnull_amount_count, sum]`.
For the example: `[["A",2,2,8],["B",1,1,9],[null,1,0,null]]`.
Group output order is not significant, but group identity is. A NULL
left key cannot join even to a NULL right key; a missing match still
leaves one left row. A zero sum and an all-NULL sum differ.

```sh
python -S -B keyed_join_aggregate_receipt.py approved.json observed.json --require-plan-sha256 SHA256
python -S -B -m unittest test_keyed_join_aggregate_receipt
```

Keep the approved input plan and its SHA-256 separately from generated
output. Check exact groups, counts and sums; missing/extra keys and
specific differing fields remain visible. No databases or files are
changed by the reviewer. Exit 0 matches, 1 differs, 2 invalid/unavailable.
Bounds: 100,000 rows per source roster, 4 MiB JSON input per file,
256 UTF-8 bytes per non-null key. It is not a SQL parser, a general
join optimizer, a collation verifier, or evidence of hidden members
when all group-level aggregates match.

## Actual results and independent controls

SQLite 3.55.0, DuckDB 1.5.6 and DuckDB 2.0.1 each ran 40 ordinary
in-memory SQL queries on seeded synthetic data, with repeated keys,
NULL, empty keys, case differences and distinct Unicode compositions.
All 120 exact native results matched the independently calculated
contract. Each engine also ran a deliberately wrong caller query
that exchanged two output group labels. Global row count and grand
sum remained equal; all three wrong outputs failed the receipt.
No spontaneous engine defect is asserted in this experiment.

The [fixed native outputs](keyed-join-aggregate-observed.json) agree
byte-for-byte after removing the engine name/version and serializing
the same deterministic records. Independent Python tests materialize
600 tiny joins and verify exact equality. A local 100,000 × 100,000
source control implied 10 billion joined rows; the reviewer derived
the exact total in about 0.10 s in one measured Python run without
creating the join. This is an arithmetic computation, not a native
10-billion-row DB benchmark.

Reproduce with `python -B keyed_join_aggregate_native.py --engine sqlite`
or `--engine duckdb` in the selected version's Python environment.
This extends the separate [scalar SUM](SCALAR-JOIN-SUM-RECEIPT.md)
and [group-membership](README.md) checks: an aggregate receipt does
not establish individual joined row identities.
