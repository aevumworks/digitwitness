# Preserve extended-year fixed-offset timestamps before boxing

[Pandas #71371](https://github.com/pandas-dev/pandas/issues/71371) reports
a silent year substitution when an otherwise valid timezone-aware scalar
is put into an array. The result may look like an ordinary date, with
the original month/day/time intact.

Use [extended_year_index.py](extended_year_index.py) with independently
known civil fields, rather than converting already-corrupted output:

```python
from extended_year_index import build_index
rows = [(10000, 2, 29, 0, 0, 0, 1), (0, 2, 29, 12, 34, 56, 789012)]
index = build_index(rows, offset_minutes=330)
```

The seven integers are year, month, day, hour, minute, second, microsecond.
The helper computes UTC ticks using exact proleptic Gregorian arithmetic,
constructs a NumPy datetime64[us] vector, then localizes UTC and converts
to one explicit fixed offset. Before returning, it compares every
actual native scalar's UTC microseconds, local fields, offset, and
submicrosecond remainder with the approved input. Constructing a Series
from the returned index also passed the actual native tests.

Scope: nonmissing homogeneous fixed-offset rows, bounded years -100000
through 100000, one million rows maximum, integer offset minutes within
±23:59. Astronomical year numbering includes year zero. No named zones,
DST, leap seconds, nanosecond precision, parsing arbitrary date strings,
or recovery of a date once its source is lost.

[Verify an actual Parquet delivery](EXTENDED-YEAR-PARQUET.md), including row identity, physical UTC ticks and fixed-offset metadata.

## Actual library experiment

Nine civil dates per offset (including leap days and boundary-crossing
UTC conversions), three fixed offsets and four scalar-boxing methods
were run in each installed pandas version. The input scalar was first
verified against independent integer arithmetic.

| Native version | Changed | Refused | Matched | Exact index controls |
|---|---:|---:|---:|---:|
| [2.2.3](extended-year-223-observed.json) | 60/108 | 12/108 | 36/108 | 27/27 |
| [3.0.6](extended-year-306-observed.json) | 60/108 | 0/108 | 48/108 | 27/27 |

The new microsecond index and its subsequent Series handoff preserved all
54 row observations across both versions (54 index and 54 Series
comparisons); an explicit scalar-array dtype alone did not fix the issue.
Refused native operations are distinguished from silent changes.

```sh
python -S -B -m unittest test_extended_year_index -v
python -B extended_year_native.py
```

The arithmetic has 300 independent standard-library datetime controls
within its supported normal range, as well as exact Gregorian 400-year
cycle checks across year zero and invalid date controls. No service/API
or external data is involved; the native index helper requires pandas
and NumPy.
