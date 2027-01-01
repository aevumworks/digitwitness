# Faster default missing-fill horizontal shift using public pandas APIs

For wide tables (such as feature matrices), pandas
[#73431](https://github.com/pandas-dev/pandas/issues/73431) reports
cost from repeatedly inserting missing columns. This separate study uses
only public pandas operations. It does not change pandas internals or
claim that the upstream patch is accepted.

`studies/column-shift/column_shift.py` moves surviving columns by position,
creates the native boundary-dtype missing series once, and concatenates
the final pieces once. Label positions remain the original positions,
including duplicate labels and MultiIndex names. The output is an
ordinary DataFrame. Only one integer offset and the normal default
missing fill are implemented; custom fill, frequency shifts, subclass
behavior and grouped shifts are outside scope. Empty frames, zero shifts
and duplicate-label-disallowing frames use the native implementation,
including its errors on the pinned versions. There is no claim about
deep copies of arbitrary Python objects in cells.

```python
import sys
sys.path.insert(0, "studies/column-shift")
from column_shift import shift_columns

# frame: ordinary pandas DataFrame
shifted = shift_columns(frame, 500)
```

```sh
python -B studies/column-shift/replay.py
```

The replay uses 259 controlled comparisons per pinned pandas version.
It checks exact values, dtypes, duplicate/multi-level column labels,
row indices, nullable types, categorical data, timezone-aware dates,
empty frames, copied attributes, duplicate-label policy, and numeric
input/output mutation isolation. A separate positional series oracle
checks the expected source column for each output; native equality alone
is not the only evidence. It tests positive, negative and beyond-width
offsets and 15 seeded heterogeneous column sequences. On both pandas
2.2.3 / NumPy 2.3.5 and pandas 3.1.2 / NumPy 2.5.5 all passed.

The timing experiment uses 200 rows, 500/1000/2000 columns,
int64 and float64, shifts 200/500/1000,
three repetitions per implementation. Every timed output is
compared exactly. These are bounded local measurements, not universal
speed, memory or RSS guarantees; small frames may be better served
by the native implementation. This adapter still constructs all
requested output columns.

Representative local median of three actual calls (1,000 integer
columns, 200 rows, shift 500):

| pandas | Native | One-shot | Native/one-shot |
| --- | ---: | ---: | ---: |
| 2.2.3 | 389.264 ms | 23.493 ms | 16.6x |
| 3.1.2 | 314.706 ms | 9.541 ms | 33.0x |

Across the twelve version/dtype/width cases, the native calls emitted
101, 401 or 901 fragmentation warnings per repetition, while the
one-shot calls emitted zero. The actual timing records are
[2.2.3](studies/column-shift/pandas-2.2.3-observed.json) and
[3.1.2](studies/column-shift/pandas-3.1.2-observed.json).
CI repeats the assertions but does not require machine-specific
timings or warning counts to match the archived measurements.
