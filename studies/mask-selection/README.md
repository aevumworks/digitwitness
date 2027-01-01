# Boolean selection: latency versus memory

A follow-up to [NumPy #33912](https://github.com/numpy/numpy/issues/33912).
The upstream author already proposed a patch; this study does not duplicate it.

For one-dimensional dense numeric arrays and explicit boolean masks, compare
`x[mask]` with `x.take(mask.nonzero()[0])`. The second form materializes
an extra integer index array. It is not an unconditional optimization.

Run in two isolated environments containing NumPy 2.3.5 and 2.6.0:

```sh
python studies/mask-selection/replay.py
```

Each capture includes 40 experiments: 10,000 and 1,000,000 items, float64
and int32, random or contiguous masks, five selection densities. Both
methods must agree on every ordered result. Eight timed repetitions alternate
order; the median includes index creation. Separate tracemalloc measurements
capture incremental allocations, not RSS. 272 additional exact byte controls
per version cover distinct NaN payloads, signed zero, infinities, reverse and
stride views and all possible masks of those small views.

## Observed tradeoff (one million float64 values)

| Version | Mask | mask / take latency | mask / take peak traced bytes |
|---|---|---:|---:|
| 2.3.5 | random 50% | 3.33x | 4,007,112 / 8,013,744 |
| 2.6.0 | random 50% | 3.13x | 4,007,112 / 8,013,744 |
| 2.3.5 | all true | 0.34x | 8,000,384 / 16,000,288 |
| 2.6.0 | all true | 0.32x | 8,000,384 / 16,000,288 |

Ratios above 1 favor take; below 1 favor direct boolean selection. These
are local Linux x86-64 Python 3.12 timings; hardware and contention were
not controlled. No general threshold is justified. If memory is constrained,
prefer direct masking; otherwise measure both on your actual distribution,
including index construction, before changing a hot path. A mask reused
across columns may justify amortizing index creation; see the separate
follow-up below. No multidimensional, object-dtype, assignment or broad
performance equivalence is asserted.

Raw results: [2.3.5](numpy-235.json), [2.6.0](numpy-260.json).


## Follow-up: reuse the same index for multiple columns

```sh
python studies/mask-selection/reuse.py
```

Two NumPy versions, 18 cases each: 100,000/1,000,000 rows,
1/4/16 aligned numeric columns (alternating float64/int32), three random
mask densities. Direct and shared-index results must match byte-for-byte for
every column, with shape and dtype verified. Six alternating-order timed
repetitions include creation of the index once per batch; all outputs are
retained until timing ends. Separate incremental traced peaks include all
result arrays. Inputs are already available and not included in memory peaks.

| Version | 1M rows, 50% mask | direct/shared time | direct/shared peak bytes |
|---|---|---:|---:|
| 2.3.5 | 1 column | 4.09x | 4,011,432 / 8,022,368 |
| 2.3.5 | 16 columns | 4.73x | 48,063,968 / 52,069,040 |
| 2.6.0 | 1 column | 2.55x | 4,011,432 / 8,022,368 |
| 2.6.0 | 16 columns | 4.42x | 48,063,968 / 52,069,040 |

Here the additional roughly 4 MB index costs about 8.3% of retained
16-column outputs, rather than about 100% for one float64 column.
This is useful when multiple columns share an explicitly identical row mask.
It does not justify reusing an index across distinct masks or different row
orders. These local medians are not guarantees; rerun on actual hardware
and workload, including allocation constraints.

Raw follow-up results: [2.3.5](reuse-235.json), [2.6.0](reuse-260.json).

## Bound the shared index memory instead of building a full index

The new small [chunked selector](bounded_mask_take.py) preallocates each
final output after counting selected rows, visits the mask in bounded
contiguous blocks, and reuses the one block-local index across all
approved columns. It writes directly into the corresponding output
slice using in-range indices. Passing `max_index_bytes` specifies the
maximum materialized integer index array, not a promise of total
process memory: output allocation, NumPy temporaries and inputs remain.

```python
from bounded_mask_take import select
outputs, receipt = select([x, y], mask, max_index_bytes=512*1024)
```

Only stable, aligned, native-endian contiguous 1D arrays with supported
fixed-width numeric dtypes and a contiguous boolean mask are admitted.
No input is mutated. The caller must keep inputs quiet during the
operation; this is not an atomic snapshot, arbitrary multidimensional
selector, object dtype path or in-place assignment. The receipt reports
actual largest materialized index array, selected count, output bytes
and chunk size, plus the declared index byte bound.

On each of NumPy 2.3.5 and 2.6.0, 12 native 1M-row experiments compared
one or four columns, random or block masks, 10/50/90% selections and
direct indexing, full shared index, 64K- and 256K-row blocks. All
ordered results matched exact bytes and dtype. Six timed repetitions
rotate strategy order, including output and index creation.
Incremental allocations were separately observed with tracemalloc.

| 1M random 50% | Direct | Full shared index | 64K-row blocks |
|---|---:|---:|---:|
| NumPy 2.3.5, one col | 7.32 ms / 4.00 MB | 1.67 ms / 8.01 MB | 1.88 ms / 4.27 MB |
| NumPy 2.3.5, four cols | 29.20 ms / 12.00 MB | 5.40 ms / 16.00 MB | 5.24 ms / 12.27 MB |
| NumPy 2.6.0, one col | 6.65 ms / 4.00 MB | 1.76 ms / 8.01 MB | 1.98 ms / 4.27 MB |
| NumPy 2.6.0, four cols | 28.04 ms / 12.00 MB | 5.79 ms / 16.00 MB | 5.08 ms / 12.26 MB |

These medians are one local timing run, not a universal speed promise.
For the 50% one-column case the actual peak block index was 263,736
bytes versus about 4 MB full index. Contiguous/dense masks may favor
direct selection; choose the explicit budget and benchmark your workload.

```sh
python studies/mask-selection/chunked.py
python studies/mask-selection/chunked_checks.py
```

The deterministic native checks cover all supported numeric dtypes,
empty and partial arrays, three mask patterns, tiny chunk budgets,
and custom float64 NaN payloads/signed zero; invalid inputs are refused.
[2.3.5 timing](chunked-235.json) · [2.6.0 timing](chunked-260.json).
