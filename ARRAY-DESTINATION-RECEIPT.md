# Equal destination contents do not establish independent delivery

[Dask #12995](https://github.com/dask/dask/issues/12995) reports skipped
writes to independent NumPy targets. The original author has already
submitted a patch; this is a separate acceptance tool rather than a
duplicate upstream contribution.

`array_destination_receipt.review` checks an independently approved
logical destination roster against materialized NumPy arrays. Each
destination record binds shape, dtype (including byte order) and SHA-256
of C-order data bytes. A matching total or one valid destination cannot
stand in for another. Reports identify missing, extra, changed,
out-of-order and reused array objects; it does not claim to detect all
shared-memory views or concurrent mutation. This receipt does not write
anything and does not attempt to make the producer's writes atomic.

```python
import numpy as np
from array_destination_receipt import record, review

source = np.arange(8, dtype=np.int64)
approved = [{"id": key, **record(source)} for key in ("a", "b")]
a, b = source.copy(), np.zeros_like(source)
assert review(approved, [("a", a), ("b", b)])["changed_ids"] == ["b"]
```

Keep the approved records before producing or mutating the destinations.
The bounded profile supports ordinary bool/int/uint/float ndarrays
(64 MiB aggregate observed data, up to 128 logical destinations);
not object arrays, distributed workers, shared-memory ownership proofs,
or durable filesystem publication. Equal numerical values with distinct
raw precision or dtype may be a mismatch by design.

## Native synchronous store

Actual Dask 2026.8.0 and 2026.11.0 with NumPy 2.3.5 each run
36 combinations of 2/3/4 independently allocated targets, two chunk
sizes, three source-identity modes and equal or distinct initial target
contents. Each version returns 12 faulty batch receipts, affecting 24
destination identities, while all 36 separate single-destination
store controls match. This demonstrates the value of a full roster for
these exact ordinary in-memory fixtures. It is not a general recommendation
to serialize distributed writes, nor an upstream fix or incidence estimate.

```sh
python -B dask_destination_replay.py --summary
python -B -m unittest test_array_destination_receipt array_destination_native_checks
```

Recorded deterministic report digests:
[2026.8.0](dask-destination-20268-summary.json),
[2026.11.0](dask-destination-202611-summary.json).
