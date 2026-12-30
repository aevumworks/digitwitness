# Stream the observed membership roster without losing provenance

The same exact grouped-membership acceptance CLI now compares each
observed row to its approved source identity and releases the matched
source values. A set retains observed identities to reject duplicates,
including repeated unexpected IDs. Discrepancies are returned in original
source order regardless of observed order. It does not weaken null,
integer, schema or source/policy pin validation.

On Python 3.12.16, comparing 100,000 synthetic CSV rows to the same rows
in reverse order produced byte-for-byte identical complete report values
against the previous implementation (commit 7c870f24676a68ea65b19942faa297689655cefa).
Tracemalloc peak additional allocation: **70,775,459 → 49,887,070 bytes**
(29.5% reduction). This is not an RSS or universal speed benchmark.
Both the CSV parser's input buffer and the complete output discrepancies
still grow with data size.

Reproduce the input and report using the original and current source
in separate interpreter runs from their respective directories:

```python
import hashlib, tracemalloc
from grouped_membership_receipt import review
def line(i):
    return f"{i:06d},g{i%100},p{i%9},{i*7}\n"
a = ("id,g,p,v\n" + "".join(map(line, range(100000)))).encode()
b = ("id,g,p,v\n" + "".join(map(line, reversed(range(100000))))).encode()
tracemalloc.start()
r = review(a, b, hashlib.sha256(a).hexdigest(), "id", ["g", "p"], "v")
print(tracemalloc.get_traced_memory()[1], r)
```

The independent test covers 64 deterministic shuffled, missing,
extra and changed row rosters, plus duplicate controls. The existing
native pandas replay and its archived expected result remain unchanged.

```sh
python -S -B -m unittest test_grouped_membership_receipt -v
python -B -m examples.pandas_group_membership_replay
```
