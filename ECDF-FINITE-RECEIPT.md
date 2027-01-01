# Check ECDF normalization against finite observations

[Plotly.py #6012](https://github.com/plotly/plotly.py/issues/6012)
reports an empirical cumulative distribution that fails to reach
100 percent when missing values are present. This independent
acceptance experiment uses the actual Plotly Express 7.3.0
trace arrays rather than screenshots. It is not a competing patch.

Four invented numeric rosters (ordinary, ties, signed, fractional),
three missing-value patterns, three normalization modes and both
orientations produced 72 native charts. Of the 48 charts with
missing values, 32 probability/percent traces have wrong cumulative
levels at the finite coordinates. The 16 count traces have the
correct finite levels, but retain extra null coordinates. All 24
no-missing controls match. Explicitly removing the missing
observations before calling Plotly produced 48/48 exact policy
matches across the same cases. These are local trace data results,
not a browser rendering or an analysis of every statistical mode.

The standard-library receipt computes the count of each distinct
finite coordinate and its cumulative fraction independently of
Plotly. Repeated source values may produce repeated x coordinates
in a trace; the final level at each distinct coordinate must be
correct. It additionally checks coordinate and cumulative ordering,
range and overshoot. Missing trace coordinates are reported
separately, not treated as proof that count-mode finite levels
are wrong.

```sh
python -S -B ecdf_finite_receipt.py ecdf-finite-example.json
python -S -B -m unittest test_ecdf_finite_receipt
```

The actual native example fails with exit 1. Input includes
`source` (finite decimals or null), ordered `trace_x` and
`trace_y` (the value and cumulative axes respectively), and
`norm`: probability, percent or count. For horizontal traces,
supply the original value axis in trace_x. The strict policy
requires missing values be absent from the trace. Exit 2 rejects
unsupported/malformed inputs. This is for unweighted standard
ECDF, not complementary, reversed, weighted or censored distributions.

Native replay uses Plotly 7.3.0, pandas 2.2.3, NumPy 2.3.5 and
narwhals 2.31.0: `python -B ecdf_finite_native.py`.
[Captured trace outcomes](ecdf-finite-observed.json).
