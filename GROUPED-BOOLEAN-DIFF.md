# Boolean change is not numeric subtraction

[pandas #73330](https://github.com/pandas-dev/pandas/issues/73330)
describes GroupBy.diff using subtraction instead of boolean XOR.
We replayed pandas 2.2.3 and 3.1.2, NumPy 2.3.5: 5,820 calls in
total, exhaustively enumerating four-row boolean and nullable-boolean
vectors, three group layouts, five positive/zero/negative lags,
and native versus explicit XOR-with-group-shift.

In each version 48/240 ordinary bool native calls raise, 128 return
different typed results, and 64 match; all 1,215 nullable Boolean
native calls raise. All 1,455 explicit XOR/shift controls match per
version, including null propagation. Numeric +/-1 or 0 is deliberately
not accepted as a true/false value even if Python considers them equal.

The stdlib reference defines within-group lag/lead by original order,
null result if either operand is missing or unavailable, XOR otherwise.
It preserves unique row identity and checks the observed roster.
Group keys in this reference are explicit nonempty strings; nullable
group keys, arbitrary comparison types, pandas fill semantics and
distributed ordering are not covered.

```sh
python -S -B -m unittest test_grouped_boolean_diff_receipt
python -m pip install pandas==3.1.2 numpy==2.3.5
python -B grouped_boolean_diff_replay.py
```

For the explicit producer control: cast to nullable Boolean, shift within
the same groups and XOR with the original. A changed source row order
changes this contract; select and retain the intended order independently.

## Accept a stored group-change export without pandas

Approve `{"periods":1,"rows":[{"id":"r1","group":"a","value":true},...]}`
using unique string IDs, source order and literal boolean/null values.
The observed JSON contains `plan_sha256` and `values`: an object mapping
each exact row ID to its captured boolean/null. Finite numerical values
may be recorded for diagnosis but never count as boolean matches.

```sh
python -S -B grouped_boolean_diff_receipt.py approved.json observed.json --require-plan-sha256 APPROVED_SHA256
python -B grouped_boolean_diff_cli_replay.py
```

Exit 0 matches; 1 typed value mismatch; 2 unavailable or malformed
evidence (including a producer failure, stale approval, missing rows or
duplicate member). Files are read-only. The actual two-version CLI replay
checks 24 captured results: 12 explicit XOR controls match, 4 native
numeric results differ, and 8 native calls fail before delivering values.
All 24 stale pins are refused. This is a source-order group comparison,
not a timezone or chronological sorting policy.

### Compare without staging the expected result dictionary

The reference API still returns a complete dictionary in group-first
source order. The receipt now consumes the same expected items once,
checks identity membership and exact typed values directly, and retains
only differing IDs. Source uniqueness and every row's type are validated
before yielding expected items; an extra or missing captured ID remains
unavailable evidence. Mixed positive, zero and negative lags retain the
same result order and semantics.

Compared to `f633ce3`, a 100,000-row synthetic roster with 100
interleaved groups, null every seventeenth row, otherwise Boolean
`bool(i % 3)`, lag one, and one numeric mismatch at the last row
produced identical full receipts. Local Python 3.12 extra traced peak
with inputs preallocated fell from 16,339,140 to 11,281,064 bytes
(31% less). Three-run medians were 0.372 s and 0.320 s.
These are receipt-comparison measurements, not pandas execution time
or total process memory. The independent 28 source/lag configurations
check exact order, nulls, type identity, duplicates and wrong rosters.
