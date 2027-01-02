# Cost centering before a float-based assignment solver

In a complete square assignment, exactly one entry from every row and column is selected. Subtracting an exact integer constant from each row and each column changes all perfect assignments by the same total offset. If the original costs have a huge common baseline, removing those offsets in Python integers before the float-based native solver can preserve distinctions lost by direct conversion.

Actual SciPy 1.17.0 and 1.18.1 with NumPy 2.3.5, each 144 invented 4x4 cost matrices (baselines 0, 2^53, 2^60 and -2^60): 79 per version had suboptimal original-integer objective from direct linear_sum_assignment, maximum gap 36. All 288 centered native solves match independently exhaustive enumeration. The original integer candidate is also verified by a residual reduced-cost certificate, including direct candidates that were suboptimal. This is a numerical representation limitation in the tested use, not a novel assignment algorithm or a claim that SciPy supports exact int64 optimization.

The adapter only accepts complete square plans, 1–64 unique row/column labels, signed integer magnitudes below 2^63; the centered maximum times n must be <=2^40. The range bound is an operating policy, not a proof of arbitrary float solver behavior: verify the certificate on original costs. Rectangular, incomplete, fractional, and partial assignments are deliberately refused; subtracting a row constant when that row need not be chosen can change the optimum.

Try the standard-library receiver on an independent approved plan:

```sh
python -S -B square_assignment_exact.py square-assignment-demo/plan.json square-assignment-demo/certificate.json --sha256 571b2e75bcbf6f46b083d3c6064015ff13bcb4a00e44a6cb397a121c84cf22dd
```

Exit 0 certificate accepted, 1 contradictory certificate, 2 malformed or unavailable evidence. The producer can call center(plan), invoke its installed SciPy solver on the returned costs, construct the exact labeled permutation, then call certify(plan,pairs). The receiver never trusts the rounded sum. Reproduce the actual two-version qualification with python square_assignment_native.py. No live allocations or real cost data were used.

Six additional 64×64 matrices per version use independently varied large row/column offsets plus small integer residuals. All 12 centered outcomes carry accepted exact certificates on the original matrix. All 12 raw choices are strictly suboptimal relative to those certified outcomes. These larger cases use the residual certificate (not exhaustive enumeration); the small cases use both.
