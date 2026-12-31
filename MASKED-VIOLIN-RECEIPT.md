# A violin plot can include hidden samples or lose a body

[Matplotlib #32922](https://github.com/matplotlib/matplotlib/issues/32922)
reports that masked samples can enter violin statistics. We ran actual
Agg-rendered violin plots on NumPy 2.3.5 and Matplotlib 3.10.8/3.11.2,
using original one-dimensional, two-column and list-of-arrays inputs.
Four explicit mask patterns (including no mask) and two hidden values
(-99 and 101) were tried for each layout. Each matching control passed
the same independently approved valid values as ordinary lists.

| Route | Matplotlib 3.10.8 | Matplotlib 3.11.2 |
| --- | ---: | ---: |
| Masked native input | 6/24 correct | 6/24 correct |
| Explicit valid-value lists | 24/24 correct | 24/24 correct |

Across 96 actual plots, 36 masked-input plots differ from the independent
summary contract. The affected fields differ by version: in 3.10.8,
30 series have a wrong median and 10 have no finite body support. In
3.11.2, 30 series have wrong means and medians, and 15 have wrong minimum
and body minimum while 15 have wrong maximum and body maximum. The
older release's other checked summary positions match. These results
do not establish that every prior release handles masks correctly or
that the entire regression started exactly in 3.11. They also do not
measure the complete KDE, pixels, or arbitrary artist transformations.

The independent receipt takes explicit integer samples with null for
missing observations, at least two distinct valid samples per series.
It checks finite min, max, mean, median and the violin body y-domain
from actual drawn artist coordinates, with 1e-9 absolute tolerance.
A null observed coordinate represents absent or nonfinite evidence
for that field and triggers review, never a match. The approved
source-plan SHA-256 must be retained separately.

```sh
python -S -B masked_violin_receipt.py plan.json observed.json --plan-sha256 APPROVED_DIGEST
python -S -B -m unittest test_masked_violin_receipt
# Optional replay with pinned versions:
python -B masked_violin_replay.py
```

Exit 0 means those checked fields match, 1 means differing or absent
fields, 2 means unavailable or invalid evidence. No real dataset,
renderer certification, or upstream patch is implied. Source is
read-only. The tested explicit-list control applies to these
bounded fixtures, not all array types or missing-value conventions.

[3.10.8 native observables](masked-violin-3108-observed.json) ·
[3.11.2 native observables](masked-violin-3112-observed.json).
