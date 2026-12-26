# A final integer total can fit, but the aggregation can still overflow

A reconciliation that uses signed 64-bit integer storage can lose its
answer during accumulation, even when every individual input and the final
mathematical sum fits. Native SQLite 3.54.1 (Node 24) and 3.55.0 (Python
3.12) were exercised with explicitly ordered, INTEGER-only input rows.

| Ordered inputs | Mathematical total | Native SUM |
|---|---:|---|
| MAX, +1, −1 | 9223372036854775807 | integer overflow |
| MAX, −1, +1 | 9223372036854775807 | exact |
| MIN, −1, +1 | −9223372036854775808 | integer overflow |
| MIN, +1, −1 | −9223372036854775808 | exact |

Native `TOTAL` returns a floating-point value, not a general replacement
for exact integer aggregation. In the two positive MAX cases its exact
binary value corresponds to integer 9223372036854775808, one greater than
the intended sum. The negative MIN cases happen to be exactly representable.
The audit converts the finite integral floating-point result back to BigInt
for comparison, not to a potentially misleading shortened display string.

```sh
node sqlite-integer-sum-audit.mjs values.json
```

Use a nonempty JSON array of canonical decimal **strings**, independently
obtained from the intended values, e.g.
`["9223372036854775807","1","-1"]`. The tool uses a disposable in-memory
SQLite database with explicit integer bindings, not a customer's
database or arbitrary SQL. It reports the exact mathematical sum, the
first out-of-range prefix index, the actual SQLite SUM/TOTAL, and whether
every possible permutation of these same values stays in range.

The all-order condition is exact: the sum of positive terms must be at
most MAX and the sum of negative terms at least MIN. Every prefix lies
between these two bounds; if either fails, ordering that sign first
achieves an out-of-range prefix. A separate exhaustive test checked
343 triples and their 2,058 permutations against this calculation.

Exit 0 means the observed SUM agrees with exact arithmetic and all orders
fit. Exit 1 means an order-sensitive or invalid-by-range SUM result,
or a disagreement with the oracle. TOTAL is diagnostic and need not
match for a SUM pass. Exit 2 means unsupported input or failed
execution. This does not inspect a real query, determine row inclusion,
evaluate decimal/currency rounding, handle NULL/REAL inputs, or guarantee
that arbitrary SQLite query plans or versions use a particular order.
The aggregate output contains numeric evidence; review before sharing.
