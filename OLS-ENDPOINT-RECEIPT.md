# Independently verify a full ordinary least-squares endpoint

[scikit-learn #35913](https://github.com/scikit-learn/scikit-learn/issues/35913)
reports incorrect final coefficients along ordinary LARS paths. Its
reporter has a candidate change and the issue awaits triage; this
study does not submit a competing patch.

We generated 64 small independent integer designs, 64 correlated
integer designs (three latent variables, eight columns, integer
noise), and four orthogonal designs. All have full column rank.
Lars was asked for all columns, with no intercept; the independent
contract is the unconstrained ordinary least-squares minimizer.

| Native scikit-learn | LARS endpoint disagreements | LinearRegression control |
| --- | ---: | ---: |
| 1.8.0 | 58 / 132 | 0 / 132 |
| 1.10.0 | 58 / 132 | 0 / 132 |

In each version, all 58 disagreements occur in correlated designs;
464 individual coefficients differ beyond 1e-8 absolute plus
1e-8 relative tolerance. No captured fit emitted a warning.
This is local synthetic data, not a claim about all estimators,
training quality, every input matrix, or regularized LARS paths.

For small full-rank integer datasets, the independent standard-library
receipt solves the normal equations over exact rational values. It
does not rely on any native floating-point solver, and returns
the expected coefficient for each ordered design column.

```sh
python -S -B ols_endpoint_receipt.py ols-endpoint-example.json
python -S -B -m unittest test_ols_endpoint_receipt
```

The example contains an actual captured wrong endpoint: exit 1.
Exit 0 means that all supplied coefficients fell within the declared
tolerances; exit 2 rejects malformed, singular or out-of-scope inputs.
Input JSON contains ordered integer rows `x`, integer response `y`,
and decimal-valued `observed` coefficients. There is no intercept
unless an explicit constant column is supplied and full rank holds.
The receipt is limited to 128 rows, 16 columns and bounded integers;
it is not a large-scale solver or an acceptance criterion for
penalized, constrained, weighted or deliberately truncated fits.

Native replay: `OPENBLAS_NUM_THREADS=1 python -B ols_endpoint_native.py`.
Both versions used NumPy 2.3.5, SciPy 1.17.0, joblib 1.5.3 and
threadpoolctl 3.6.0. See [1.8.0](ols-endpoint-180-observed.json) and
[1.10.0](ols-endpoint-1100-observed.json) outcome rosters.
