# Retain exact fixed-offset timestamps without the repeated allocation growth

[Arrow issue 56539](https://github.com/apache/arrow/issues/56539) reports a
retained timedelta allocation per fixed-offset timestamp conversion. A
local workaround is to cast only the timezone representation to UTC, then
convert each value to a cached Python fixed-offset timezone. This preserves
the stored UTC instant and explicitly materializes the offset-aware wall time.
The helper processes bounded chunks; iterate without building a whole output
list when you only need one value at a time.

```python
from fixed_offset_conversion import iter_fixed_offset
for value in iter_fixed_offset(arrow_array, chunk_size=4096):
    consume(value)  # datetime or None
```

Supports PyArrow timestamp arrays and chunked arrays, explicit ±HH:MM
timezones, seconds/milliseconds/microseconds. It rejects named zones,
nanoseconds (Python datetime cannot represent them exactly), and out-of-scope
types. It does not preserve the original timezone text, object identity, or
subsecond precision beyond microseconds. Python's datetime range still
applies. No source data modified.

## Actual observations

CPython 3.12.16, Linux x86_64, PyArrow 25.0.1 and 27.0.0. Each version:
180 output values checked against independent integer-tick arithmetic
and original native output (5 offsets ×3 units ×2 array arrangements ×6
values, including negatives and nulls). All matched ISO-format and fold.

Seven fresh processes per version each converted 30,000 values after one
warmup, then garbage-collected and measured the change in
sys.getallocatedblocks(). For native +01:00, -03:30, +00:00, retained
block deltas ranged from 30,027 to 30,096 across the two versions; adapter
226–420; native named UTC controls 2 and 39. Notably +00:00 also showed
growth in our environment, unlike the reporter's CPython 3.14 observation.
These are retained allocation-block counts, not bytes, process RSS,
or proof of zero leaks. The correction is an independent user-level
adapter, not a native Arrow patch.

```sh
python -m pip install pyarrow==27.0.0
python -B fixed_offset_native.py
python -B fixed_offset_memory_suite.py
python -B -m unittest test_fixed_offset_conversion fixed_offset_native_checks
```

The [actual observed counts](fixed-offset-memory-observed.json) are
retained; native CI uses wide ratio bounds rather than exact block counts.

## Actual Linux process-memory stress

The allocated-block finding was followed by a real resident-memory experiment
in 12 fresh CPython 3.12.16 Linux processes: both Arrow versions, native full
list, adapted list, adapted streaming consumer, two alternating repetitions.
Each processes four rounds of 250,000 distinct signed microsecond ticks
(1,000,000 values) from a fixed +01:00 input array. All outputs had the same
independent integer-tick SHA-256; the offset of every value was checked.
The streaming consumer does not retain an output list. All modes use the
same input, consume every value, and hash in the same order. NumPy 2.3.5
constructs the bounded input array.

Median memory increase from the warmed baseline (KiB):

| Arrow | Native list, current / peak | Adapter list, current / peak | Streaming, current / peak |
|---|---:|---:|---:|
| 25.0.1 | 68,476 / 68,450 | 4,576 / 13,786 | 356 / 256 |
| 27.0.0 | 68,472 / 68,374 | 4,104 / 14,336 | 356 / 384 |

Current RSS is independently read from Linux procfs before and after a
garbage collection; peak is the change in process historical high-water RSS
reported by resource.getrusage. They need not have exactly identical
accounting. Neither is total process memory, object size, or proof of zero
retained memory. The list mode intentionally materializes comparable
results; streaming is useful when the downstream consumer does not need a
list. This is a synthetic memory experiment, not a production throughput
benchmark, and the numerical observations may vary by machine.

```sh
python -m pip install pyarrow==27.0.0 numpy==2.3.5
python -B fixed_offset_rss_native.py native
python -B fixed_offset_rss_native.py list
python -B fixed_offset_rss_native.py stream
python -S -B -m unittest test_fixed_offset_rss_evidence
```

See [all 12 raw process observations](fixed-offset-rss-observed.json).
Each invocation is an independent process. Native CI checks the exact
million-value checksum and broad relative resident-memory behavior rather
than requiring the captured KiB numbers.
