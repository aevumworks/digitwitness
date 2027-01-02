# Integer classifier threshold acceptance

[scikit-learn #35929](https://github.com/scikit-learn/scikit-learn/issues/35929)
reports a returned ROC or DET threshold that does not reproduce its reported
false-positive rate for adjacent large integer scores.

Native sklearn 1.9.1 and 1.10.0, NumPy 2.6.0 and SciPy 1.18.1 each evaluated
24 invented cases (6 integer starting values, two input orders, two curves).
In each version, 14 of 24 returned threshold rosters had a count mismatch
when the actual finite threshold was reapplied to the original exact
integer values. The controls with independently prescribed thresholds
and known counts all passed. No model training or decision policy is implied.

The receipt compares actual threshold/count rows with independently approved
original signed int64 scores and binary labels. A finite threshold is a
decimal integer string; explicit infinity is represented by `"+inf"` or
`"-inf"`. This avoids promoting an integer source to binary64 during
comparison. Native rate observations are converted into integer counts
for these unweighted two-positive, two-negative fixtures only. No claim
is made about weighted rates, float scores, all possible threshold
rosters, or an upstream fix. A correctly reported subset can pass;
this checks each declared operating point, not curve completeness.

```json
{"scores":[9007199254740992,9007199254740993],"labels":[0,1]}
```

Actual output contract:
```json
{"rows":[{"threshold":"9007199254740993","fp":0,"tp":1}]}
```

```sh
python -S -B classifier_threshold_receipt.py approved.json APPROVED_SHA256 actual.json
python -S -B -m unittest test_classifier_threshold_receipt
python -B classifier_threshold_native.py
```

Exit 0 matches, 1 differs, 2 evidence unavailable. Inputs stay unchanged.
Native captures record actual returned integer-valued threshold and count
rows, discrepancy positions and explicit integer controls. The CLI uses
standard Python only; native replay requires the versioned scientific stack.

## Generate all exact integer operating points

For the unweighted binary signed-int64 scope, the standalone sweep
aggregates tied scores before emitting exact FP/TP counts at every distinct
threshold, plus an initial positive-infinity row. It uses one count
aggregation and one descending sort, rather than rescanning all
observations per cutoff. The resulting JSON can be fed directly to the
independent receipt above.

```sh
python -S -B classifier_threshold_sweep.py approved.json APPROVED_SHA256 > curve.json
python -S -B classifier_threshold_receipt.py approved.json APPROVED_SHA256 curve.json
python -S -B -m unittest test_classifier_threshold_sweep
python -S -B classifier_threshold_sweep_benchmark.py
```

The generator emits denominators and exact integer counts, not floating-point
rates or thresholds. 200 seeded independent oracle comparisons across
signed values, ties and large integers passed. A 2,000-observation case
with 2,001 distinct operating points produced exactly the same rows as
repeated scan checks; one local measurement was 0.00881 s versus 1.354 s
(~154x) with output SHA-256
`e74f94d5d44c3d9ac31e67d68dfae56b95b5eb6400937095f8b8078f71e94ac7`.
This compares these two local algorithms on one input, not sklearn speed
or a universal performance result. It does not select a policy or train a model.

## Check actual threshold CSV delivery

For an independent, complete **unweighted** operating-point roster, use
a score file with header `score,label` and exact signed integer decimal
values. The actual threshold file must have header `threshold,fp,tp`,
with finite thresholds in descending distinct order and integer counts.
Select the required format explicitly: `finite` (no infinity sentinel)
or `with-infinity` (the first row must be +inf,0,0).

```sh
python -S -B classifier_threshold_csv.py scores.csv APPROVED_SHA256 thresholds.csv --roster finite
```

This checks every expected cutoff, order, count, missing and extra rows,
not just the reported subset. It reads source and delivered CSV without
modification. No binary64 conversion, fractional scores, weighted rates
or threshold selection policy. For JSON or incomplete operating-point
subsets, use the original receipt above.

The actual sklearn `confusion_matrix_at_thresholds` native function in
versions 1.9.1 and 1.10.0 preserves the tested integer thresholds.
Each wrote 24 actual score/threshold CSV pairs covering ties and large
signed integer values (342 finite rows per version). All 48 native
deliveries passed the independent sweep-based receipt. A further 192
real file comparisons rejected a missing row, reversed order, changed
threshold despite unchanged counts, or changed count despite unchanged thresholds. This is a
tested alternative for the specific unweighted integer use case,
not proof of every sklearn scoring path.

```sh
python -S -B -m unittest test_classifier_threshold_csv
python -B classifier_threshold_csv_native.py
```

Native captures: `classifier-threshold-csv-191.json`, `classifier-threshold-csv-110.json`.

## Try actual captured CSVs without installing sklearn

[Download the 14 KB trial ZIP](examples/classifier-file-trial/classifier-file-trial.zip),
extract to a new directory, then run `python -S -B classifier_file_trial.py`.
It contains fictional score CSVs and real previously captured ROC and
integer confusion-matrix threshold CSV outputs from sklearn 1.9.1 and 1.10.0.
Eight deliveries match; four boundary ROC deliveries are rejected. The
script checks file digests before invoking the standalone CSV receiver.
It does not re-run sklearn or modify the input files. The native capture
can be regenerated with the relevant SDK version:

```sh
python -B classifier_file_trial_capture.py
python -S -B build_classifier_file_trial.py > trial.zip
```

The captured example manifest is part of the trial, not authority over
real external files. For your own data retain an independent approved
source pin and explicit finite/infinity roster policy.
