# A correct partial mean can carry the wrong denominator

[Dask #12976](https://github.com/dask/dask/issues/12976) describes
`da.ma.average(returned=True)` returning the correct mean but including
masked entries in its unweighted sum of weights. Combining such partial
means using the returned denominators changes the final result.

The dependency-free receipt independently computes the exact included
sum and count of each approved group, then compares the reported group
mean and denominator and the weighted composition of the observed means.
A correct combined mean by coincidence does not conceal a bad denominator.
The plan is an ordered, unique group roster with integer values and
explicit boolean **exclusion** masks (true means excluded); it requires a
nonempty included sample in every group. Observed mean strings are exact
integers, decimals or fractions, not rounded approximation strings.
Use exact rational summaries when the decimal expansion does not terminate.
Only implicit equal weights are in scope, not real-valued weights,
missing-label inference, all-masked groups or approximate floating-point
acceptance.

Approved plan example:

```json
[{"id":"a","values":[1,99],"excluded":[false,true]},
 {"id":"b","values":[3,5],"excluded":[false,false]}]
```

Observed example:

```json
[{"id":"a","mean":"1","count":2},{"id":"b","mean":"4","count":2}]
```

```sh
python -S -B masked_mean_receipt.py plan.json observed.json --plan-sha256 APPROVED_SHA256
```

The means match; the first denominator should be 1, not 2, and the
combined mean should be 3 rather than 5/2. Exit 0 exact, 1 discrepancy,
2 invalid/unavailable. No files are modified.

## Native evidence

Dask 2026.8.0 and 2026.11.0 with NumPy 2.3.5 each exercise 36 actual
synchronous cases: two disjoint sample groups; three masks per group;
two chunk sizes; implicit weights versus explicit all-one weights.
All partial means are exact for these fixtures. Each version has
16 denominator discrepancies and 12 incorrect combined means.
All explicit all-one controls pass. This is a bounded synthetic
experiment, not a general replacement for a distributed average or
a production frequency claim.

```sh
python -B masked_mean_native_replay.py --summary
python -S -B -m unittest test_masked_mean_receipt
```

The deterministic full observed report digests:
[2026.8.0](masked-mean-20268-summary.json),
[2026.11.0](masked-mean-202611-summary.json).
The replay without --summary prints all observed groups and verdicts.
