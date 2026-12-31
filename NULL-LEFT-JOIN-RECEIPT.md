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
