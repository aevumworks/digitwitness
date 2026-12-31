# Copy completion versus destination bytes

A successful copy return does not independently establish destination
delivery. Given an explicitly selected PyArrow filesystem and independently
approved file length and SHA-256, the read-only adapter checks the destination.
It does not execute copies, retries, credential discovery or publication;
it checks bytes observable at one read, not persistence or durability.

```python
from arrow_copy_readback import verify_file
receipt = verify_file(approved_filesystem, approved_path,
                      expected_size=approved_size,
                      expected_sha256=approved_sha256)
assert receipt["status"] == "match"
```

Status is match, different, missing, or unavailable. A file larger than the
approved size need not be hashed. Hashing is bounded to an approved size at
most 64 MiB; no recursive traversal.

[Apache Arrow issue #56524](https://github.com/apache/arrow/issues/56524)
motivates the experiment. On both PyArrow 25.0.1 and 27.0.0, a local synthetic
filesystem with an in-memory sink was evaluated with three chunk sizes,
threading on/off, and four destination behaviors. Each version had 24
successful native copy returns; six deliberate close failures did not commit
a file, six short writes and six same-size changed writes were synthetic
destination controls, and six correct deliveries matched. Readback correctly
distinguished all 48 outcomes. The reported close failure was exercised
without any remote service or credentials. Short/changed controls are
intentionally injected destination behavior, not separately claimed Arrow bugs.

Replay with PyArrow installed:
```sh
python -B arrow_copy_readback_replay.py
```
