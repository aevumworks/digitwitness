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
