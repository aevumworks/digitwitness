# Stream observed grouped covariance without changing exact row evidence

The rolling covariance receipt still calculates the exact rational
sample covariance for each approved full last-N group window. It compares
each observed row while reading it, rather than building a second entire
dictionary of rational values. Duplicate observed (group, ID) pairs still
fail, and source order controls missing and different ordinals. Group and
ID sets for cross-group placeholder classification are created only on
the first unexpected row. A permitted null placeholder cannot hide a
nonnull wrong-group value or a missing approved row.

Synthetic 75,000 source rows, 100 groups (i % 100), window 10, x=i and
y=2*i, receiver rows in reverse order:
1,564,738 source bytes and 1,328,715 receiver bytes. The full old/new
reports were identical. Python 3.12 tracemalloc additional peak
allocation fell from 48,564,621 to 36,950,043 bytes (23.9% less).
This is a local extra-allocation comparison, not a total RSS or speed
guarantee. Source and observed identity inventories still grow with row
counts, and the previous public expected/observed helpers remain.

The independent centered-fraction oracle and added 32 shuffled
discrepancy rosters (strict and permitted-null cross-group policies)
verify exact source ordering, missing rows, changed values, extras,
cross-group null/non-null and duplicate refusal.

```sh
python -S -B -m unittest test_grouped_covariance_receipt -v
python -B -m examples.pandas_group_covariance_replay
```

The actual pinned pandas 3.1.2 / NumPy 2.5.5 replay matches the
archived observation exactly (12 native cases and 12 independent group
controls). The local pandas 2.2.3 / NumPy 2.3.5 replay also yields the same
case outcomes; only its recorded version labels differ.
