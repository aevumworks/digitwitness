# Standardization receipt: units and close observations

Standard scores of a finite nonconstant sample should reflect the actual input values under an explicit degrees-of-freedom convention. A successful all-zero vector can conceal an overflowing standard deviation; merely rescaling all values by their maximum magnitude can also lose accuracy for close observations.

Approve the original finite binary64 inputs in canonical hexadecimal notation and the effective ddof. The standard-library oracle computes the mean and centered variance using exact rational arithmetic on those actual binary64 values. It then evaluates each signed normalized score via a high-precision square root. An observed hexadecimal vector must match within absolute tolerance 1e-10; null in the observed vector denotes a nonfinite result, not a missing source value.

```json
{"values":["0x1.0000000000000p+0","0x1.0000000000000p+1","0x1.8000000000000p+1"],"ddof":1}
```

Expected output: hexadecimal encodings of -1,0,1. Pin the approved input before independently capturing the actual output.

```sh
python -S -B zscore_receipt.py plan.json actual.json --plan-sha256 APPROVED_SHA256
python -S -B -m unittest test_zscore_receipt
```

Exit 0 match, 1 difference/nonfinite output, 2 invalid evidence. Scope: finite nonconstant 1D samples of at most 512 values, 0 ≤ ddof < sample length. Not a universal numerical accuracy guarantee or an upstream patch. The optional pure power-of-two scaling/pivot-centered helper is evaluated against the separate rational oracle on each plan; it does not claim correctness for all possible inputs.

## Native experiment

SciPy 1.17.0 and 1.18.0, NumPy 2.3.5: five families (positive, signed, symmetric, close, mixed), seven scales from 1e-300 to 1e300, three ddof settings, 105 sample plans/version. Each version:

- native SciPy zscore: 69/105 vectors disagree, 27 of those all zero;
- divide by max absolute value then native zscore: 21/105 disagree, all in the close-valued family;
- power-of-two scaling with pivot-centered differences: 105/105 match the independent rational reference within 1e-10.

There are 420 actual SciPy calls across the two versions and 210 separate pure-helper outputs; results are bounded to the generated inputs, not evidence that the optimizer is fixed universally. Motivation: [SciPy #27490](https://github.com/scipy/scipy/issues/27490). No upstream changes were made.

```sh
python -m pip install scipy==1.18.0 numpy==2.3.5
python -B zscore_replay.py
```

Versioned captures retain exact observed hex values for the two illustrative samples and counts; native CI checks those result classifications to avoid treating last-bit machine differences as failures.
