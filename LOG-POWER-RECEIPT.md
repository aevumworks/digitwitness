# A log-axis power boundary can jump by a full decade

[Matplotlib #32927](https://github.com/matplotlib/matplotlib/issues/32927) describes floating-point logarithm errors near exact integer powers. The independent checker uses **no logarithms**: compare a finite binary64 input's exact integer ratio with integer powers until the enclosing lower and upper powers are established. Scope: integer bases 2–16, input 1 through 2^48 inclusive, exact adjacent integer powers representable in binary64. Negative exponents, noninteger bases and full plotting/display policy are outside this narrow contract.

```sh
python -S -B log_power_receipt.py plan.json actual.json --plan-sha256 APPROVED_SHA256
python -S -B -m unittest test_log_power_receipt
```

The approved plan contains `base` and canonical Python `float.hex()` string `x_hex`. Capture lower and upper outputs as `lower_hex`, `upper_hex` (null for nonfinite). The verifier separately reports lower and upper mismatches and checks the exact rational input rather than decimal text or rounded logarithms. Exit 0 exact, 1 discrepancy, 2 invalid/unavailable input. This doesn't claim to reproduce all Matplotlib locator behavior.

Actual Matplotlib 3.10.8 and 3.11.2 (NumPy 2.3.5) each checked 569 exact-power/adjacent-binary64 cases with bases 2–16 and powers 0–12 inside the approved domain. Per version the private lower helper disagreed in 173 inputs (10 exact, 153 immediately below, 10 immediately above); upper helper disagreed in 153 (13 exact, 7 below, 133 above). These are particular private numerical helper outputs, not observed chart-rendering failure rates. Floating-point behavior may differ by runtime, so retain native captures alongside the independent oracle.

```sh
python -m pip install matplotlib==3.11.2 numpy==2.3.5
python -B log_power_native.py
```

[3.10.8](log-power-3108.json), [3.11.2](log-power-3112.json).
