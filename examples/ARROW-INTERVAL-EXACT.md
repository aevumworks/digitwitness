# Calendar intervals are not one number

[Arrow #56422](https://github.com/apache/arrow/issues/56422) reports that
the new Month and DayTime intervals lack a default NumPy/pandas bridge.
We tested actual PyArrow 25.0.1/pandas 2.2.3 and PyArrow 27.0.0/pandas 3.1.2,
including nonzero-offset slices, empty chunks, nulls, negative components
and maximum signed 32-/64-bit fields.

With 27.0.0, 45 layout/bridge comparisons produced 33 exact results and 12
explicitly unsupported default NumPy/pandas conversions (Month and DayTime
across all three layouts). The pandas ArrowDtype extension, scalar
conversion, and independent buffer projection preserved the literal fields.
The 25.0.1 version lacks the two newer interval types; its 15 applicable
MonthDayNano comparisons were exact. Unsupported is not a successful
conversion and is not evidence of silent corruption.

An interval's months, days, milliseconds or nanoseconds remain distinct.
One month is not a fixed 30 days, signed components can disagree, and
null is not a zero interval. Do not normalize into elapsed time without
a declared calendar policy. In JSON the integer fields are canonical
decimal strings, so even signed int64 endpoints survive a consumer that
uses binary64 for ordinary JSON numbers.

```python
import pyarrow as pa
from arrow_interval_exact import export_interval

arr = pa.array([(1, 0, 0), (0, 30, 0), None], type=pa.month_day_nano_interval())
print(export_interval(arr))
# {"type": "month_day_nano_interval", "rows": [["1","0","0"],["0","30","0"],None]}
```

The buffer reader uses exact signed-width slots and validity bits on
little-endian Arrow arrays/chunked arrays, ignoring null-slot bytes.
It is not a replacement for Arrow's calendar arithmetic or a NumPy
duration conversion. The read-only receipt compares an independently
approved JSON snapshot to a separately observed typed snapshot:

```sh
python -S -B arrow_interval_exact.py approved.json observed.json \
  --require-approved-sha256 <approved-source-digest>
```

Exit 0 = same type, row count, literal fields and null positions; 1 =
mismatch; 2 = unsupported or invalid evidence. The checker does not
print actual field values, mutate arrays/files, or certify calendar math.

Native exact controls: [25.0.1](arrow-interval-observed-223.json) /
[27.0.0](arrow-interval-observed-312.json).

```sh
python -m pip install pyarrow==27.0.0 pandas==3.1.2 numpy==2.5.3
python -B -m examples.arrow_interval_replay
python -S -B -m unittest test_arrow_interval_exact -v
```
