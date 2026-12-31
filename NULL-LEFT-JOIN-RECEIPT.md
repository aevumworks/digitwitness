# Left join row-pair identity with nullable keys

A joined table can keep the same number of rows yet attach the wrong right-side
identity, or silently replace a match with a no-match placeholder. The receipt
checks the **multiset of source row ID pairs**, not just row count or aggregated
values. Motivation: [pandas #73398](https://github.com/pandas-dev/pandas/issues/73398).

Native pandas 2.2.3 and 3.1.2 were exercised on synthetic two-column keys,
varying missing datetime, nullable integer, Python-backed string or object keys, left/right
row order, sort flag, right duplicate matches and both-key null cases.
An independent literal key oracle normalizes missing values to null at
the source-plan level and retains distinct IDs for each duplicate right row.

| Native route | pandas 2.2.3 (128 cases) | pandas 3.1.2 (128 cases) |
|---|---:|---:|
| MultiIndex left join | 8 exact, 56 wrong, 64 errors | 8 exact, 56 wrong, 64 errors |
| MultiIndex inner join | 128 wrong | 128 exact |
| Ordinary left merge | 128 exact | 128 exact |

Across both versions, 768 native executions, including 112 wrong left joins,
128 left-join errors and 128 older-version wrong inner joins. Of returned
left-join results, 64 wrong cases had the expected total number of pairs.
The merge comparison is an independently observed control, not a general
claim about every pandas merge or an upstream patch.

Use the dependency-free receipt with a separately approved JSON plan:

```json
{"left":[{"id":"l1","key":["a",null]}],
 "right":[{"id":"r1","key":["a",null]},{"id":"r2","key":["a",null]}],
 "match_nulls":true,"inner":false}
```

Expected observed roster: `[["l1","r1"],["l1","r2"]]`.
An unmatched left row uses a null right identity, distinct from a matched
right row whose key contains null. Output order is irrelevant but pair
multiplicity matters. `match_nulls` and `inner` must be specified explicitly.

```sh
python -S -B left_join_pair_receipt.py plan.json observed.json --plan-sha256 APPROVED_DIGEST
python -S -B -m unittest test_left_join_pair_receipt
```

Exit 0 matches, 1 differs, 2 unavailable/invalid plan. The receipt only
supports literal string/integer/null key parts, unique per-side string IDs,
1–4 key components and bounded pair counts. It does not run a join producer
or interpret arbitrary datetime formats. The native replay maps synthetic
literal day numbers into datetime columns; its approved logical key identity
is fixed before conversion. No real customer records or database are used.

## Apply directly to two source CSVs and a delivered join CSV

For literal text keys, use the CSV adapter without pandas or manual JSON
conversion. Provide independent approved byte digests for both source
tables, the key columns, source ID columns, and an explicit reserved null
token. The observed table must have both source row ID columns.

```sh
python -S -B csv_left_join_review.py left.csv right.csv output.csv \
  --left-sha256 LEFT_APPROVED_DIGEST --right-sha256 RIGHT_APPROVED_DIGEST \
  --left-id left_id --right-id right_id --key customer --key end \
  --null-token '<NULL>' --null-policy match
```

Repeat `--key` for each key component (one to four). Use
`--null-policy never` for SQL-style nonmatching nulls, or `--inner` for an
inner join. The supplied null token is reserved in projected keys and right
output IDs; it must not represent genuine literal data. Empty key strings,
leading zeros, quoted commas and newlines are preserved literally, with no
numeric/date inference. The adapter uses ordinary UTF-8 CSV (optional BOM,
comma and double quote), rejects ambiguous headers, bounds each file to
8 MiB and 100,000 data rows, and never writes the files. Blank IDs are invalid.
Output order does not matter. Exit 0 matches, 1 differs, 2 unavailable.

Run `python -S -B csv_left_join_trial.py` to verify nine synthetic actual
file cases (three passes, four detected differences, two unavailable), using
Chinese/space paths and literal keys 001 versus 1, null versus empty, comma
and newline. `python -B csv_left_join_native.py` additionally checks three
actual exported pandas join CSVs per installed release. On the separate
object-key fixture, 2.2.3 left and inner join fail while merge passes;
3.1.2 all three pass. That difference is expected for this distinct fixture,
and does not negate the broader earlier experiments. Original source and
delivered output bytes are verified unchanged in every trial.

## Produce a clean row-pair roster directly from approved CSVs

The companion producer resolves the declared key matches using a stable
sorted index and binary search, independently of the receipt's hash-group
oracle. It emits **only** the two source ID columns, including a reserved
null token for an unmatched right row, not a full joined table. Distinct text
keys, duplicate right matches and source row order are retained, and no
date or numeric inference occurs. It rejects nonunique IDs, unapproved
sources and outputs beyond 100,000 pairs or 8 MiB.

Use a binary-preserving shell and choose a **new** output filename:

```sh
python -S -B csv_left_join_pairs.py left.csv right.csv   --left-sha256 LEFT_APPROVED_DIGEST --right-sha256 RIGHT_APPROVED_DIGEST   --left-id left_id --right-id right_id --key customer --key end   --null-token '<NULL>' --null-policy match > pairs.csv
python -S -B csv_left_join_review.py left.csv right.csv pairs.csv   --left-sha256 LEFT_APPROVED_DIGEST --right-sha256 RIGHT_APPROVED_DIGEST   --left-id left_id --right-id right_id --key customer --key end   --null-token '<NULL>' --null-policy match
```

Both commands also support `--inner` and `--null-policy never`.
The producer writes only stdout after validation; do not redirect onto
an existing source. Eight literal CSV policy/order cases, wrong digest
controls and a 160,000-pair fanout refusal exercise actual CLI calls.
In addition, the native replay compared 16 cases each on pandas 2.2.3
and 3.1.2 (272 actual returned row pairs): the independent receipt and
ordinary native merges agreed with the producer in all 32 cases.
This is a narrow pair plan, not a general DataFrame engine.

```sh
python -S -B -m unittest test_csv_left_join_pairs
python -B csv_left_join_pairs_native.py
```

[2.2.3 observations](csv-left-join-pairs-223-observed.json) ·
[3.1.2 observations](csv-left-join-pairs-312-observed.json).
