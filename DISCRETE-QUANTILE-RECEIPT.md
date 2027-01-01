# Discrete quantile rank and query-result receipt

A discrete percentile returns an actual selected member, not an interpolated number. Explicitly approve the value roster, decimal fraction in [0,1], and ascending or descending order. Null values are omitted. For nonempty input, the zero-based rank is `max(0, ceil(n*fraction)-1)`. The exact integer/rational oracle does not depend on a database or binary floating-point rounding.

```json
{"values":[1,3,7,9,null],"fraction":"0.5","order":"desc"}
```

Expected capture: `{"status":"ok","value":7}`. Execution failures must be reported as `{"status":"error","value":null}`, not mistaken for a successful null aggregate. A genuine all-null/empty input yields successful null.

```sh
python -S -B discrete_quantile_receipt.py plan.json actual.json --plan-sha256 APPROVED_SHA256
python -S -B -m unittest test_discrete_quantile_receipt
```

Exit 0 match, 1 unexpected result or execution error, 2 invalid evidence. Scope is Type-1 discrete quantiles of bounded signed integer/null inputs and decimal fractions (up to 18 decimal digits), not continuous interpolated quantiles, arbitrary database expressions, or a guarantee about a producer's binary64 rounding.

## Native syntax and rank experiment

DuckDB 1.4.4 and 2.0.1 each executed 560 actual queries covering ten synthetic value patterns, seven fractions, both directions, canonical and alias syntax. Each version had 140 binder errors on the tested ordered-set `quantile(q ORDER BY x)` alias. The ordinary ascending two-argument `quantile(x,q)` form matched all 70 controls/version. This confirms the distinction described in [DuckDB #31024](https://github.com/duckdb/duckdb/issues/31024).

Separately, in 1.4.4 ten **successful** descending fraction-zero calls (five inputs each in the canonical ordered form and `percentile_disc ... WITHIN GROUP`) returned the minimum instead of the maximum. In 2.0.1 both canonical descending forms matched all 70 controls, including fraction zero. No upstream changes were made.

```sh
python -m pip install duckdb==2.0.1
python -B discrete_quantile_replay.py
```

The two versioned captures retain error-vs-value counts and exact example plans. Results are local synthetic SQL only, not claims about hosted databases or all query syntax.

## Review a whole percentile report with one sort

Use the same approved values for many independently named queries. This
avoids repeating the sort and distinguishes missing queries, failed
queries, wrong values and unexpected result identities. The previous
single-query contract is unchanged.

```json
{"values":[1,3,7,9,null],"queries":[
  {"id":"median-ascending","fraction":"0.5","order":"asc"},
  {"id":"median-descending","fraction":"0.5","order":"desc"}
]}
```

Actual receiver capture:

```json
{"median-descending":{"status":"ok","value":7},
 "median-ascending":{"status":"ok","value":3}}
```

```sh
python -S -B discrete_quantile_receipt.py plan.json actual.json --batch --plan-sha256 APPROVED_SHA256
```

Each unique query name is pinned in the approved plan. The observed object
can arrive in any key order; missing and extra keys fail, and duplicate
JSON members are invalid evidence. Each query retains the single-review
verdict and reason. A successful null and an execution error are not
interchangeable. Bounds: 100,000 integer/null values and up to 4,096
queries. Descending lookup uses the reverse position in the same sorted
array. No database execution is performed by the receipt.

On Python 3.12.16, 100,000 invented values (including nulls and signed
integers above binary64 exact precision), 200 named queries and three
alternating measurements: repeated single-query sorts took median
11.011 seconds, shared sort 0.042585 seconds (about 259×). The complete
expected result map was byte-identical, SHA-256
`879a454a15d9bc65f3df9f7b1ed1db9308e8bb41fa0bf4ff791a0425ee2c07a8`.
This is an in-memory deterministic oracle benchmark of one input array,
not database query performance. Exact Decimal rank controls include
both endpoints, duplicates and full signed int64 extremes.

```sh
python -S -B discrete_quantile_batch_benchmark.py
python -B discrete_quantile_batch_native.py  # NumPy 2.3.5
```

The latter actually evaluates NumPy's inverted-CDF quantiles for six
invented value families and 18 queries each in both directions
(108 total), with exact dyadic fractions and no unnegatable minimum
in the negation-based descending adapter. All 108 matched. It does
not claim binary64 equivalence for arbitrary decimal fractions.
