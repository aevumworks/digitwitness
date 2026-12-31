# Layout-independent shortest-path acceptance

The same dense adjacency matrix in two memory layouts should describe
the same directed graph. [SciPy #27524](https://github.com/scipy/scipy/issues/27524)
reports that Fortran-contiguous input can instead return incorrect
distances. This is a numerical correctness experiment, not a proposed
upstream fix.

Actual native Python 3.12 / SciPy 1.17.0 / NumPy 2.3.5 experiment:
12 small invented directed graphs, 4 storage layouts, 3 methods,
144 calls. The integer Dijkstra receiver is independently checked
against Bellman-Ford and an exhaustive 729 three-vertex graph grid.

| Input layout | auto failures / 12 | Floyd-Warshall failures / 12 | Dijkstra failures / 12 |
|---|---:|---:|---:|
| C contiguous | 0 | 0 | 0 |
| Fortran contiguous | 12 | 12 | 0 |
| Strided view | 0 | 0 | 0 |
| Fortran normalized to C | 0 | 0 | 0 |

All source arrays retained their values. The 24 wrong results were
accompanied by an unraisable ValueError; the calls nonetheless returned
matrices. Correctness is verified cell by cell, including disconnected
pairs, not by shape or return status. The C normalization and Dijkstra
controls are evidence for these exact graphs only.

```sh
python -S -B -m unittest test_shortest_path_receipt
# Native replay:
python -m pip install numpy==2.3.5 scipy==1.17.0
python -B shortest_path_replay.py > actual.json
```

Native replay prints the expected diagnostics for the failing controls.
The checked-in capture preserves each observed matrix and error type.

## Apply to a small independent delivery

Prepare an approved JSON adjacency matrix: square, integer weights
0..1e9, diagonal zero, zero means no edge, maximum 256 vertices.
The output is a JSON square distance matrix using integers or null
for unreachable vertices. Do not encode disconnected pairs as zeros.

```sh
python -S -B shortest_path_receipt.py graph.json output.json --require-graph-sha256 APPROVED_GRAPH_SHA256
```

Exit 0 = exact matching distances, 1 = discrepancy, 2 = unavailable.
The graph pin must come from independent approval. Files remain
unchanged. Negative weights, zero-weight edges, fractional weights,
undirected inference, predecessor tie choices, and real routing
accuracy are outside this contract.

## Check the predecessor witness independently of the distance matrix

A downstream caller reconstructing a shortest route needs more than
correct numeric distances. Equal-cost route ties may legitimately
produce different predecessors. For the existing positive-integer directed
edge contract, a valid predecessor of reachable vertex j from source i
must be an actual incoming neighbor with strictly smaller independent
distance, such that its independent distance plus edge weight equals
the independent distance to j. Each backward step decreases distance,
so any valid witness terminates at the source without cycles. Unreachable
vertices and the source itself must have null predecessors.

Use a JSON observed object with `distances` and `predecessors` square
matrices (integer vertex indices or null; map SciPy's -9999 sentinel
to null first). The receipt checks both against the approved graph
without insisting on one tie-break order.

```sh
python -S -B predecessor_witness.py graph.json observed.json --graph-sha256 APPROVED_SHA256
python -S -B -m unittest test_predecessor_witness
```

Exit 0 both pass, 1 discrepancy, 2 unsupported inputs. No input file is
changed. This is a bounded graph-only contract, not real-world routing.

Native SciPy 1.17.0 and 1.18.1 (NumPy 2.3.5) each ran 156 actual calls
with `return_predecessors=True` on the prior 12 graphs plus an equal-cost
tie graph, 4 layouts and 3 methods. In each version 26 calls have
incorrect distances, while only 2 have predecessor witnesses that fail
the independent recurrence. The two failure modes are not equivalent.
All C-contiguous, strided, F-to-C, and Dijkstra controls pass both.
A deliberately incorrect predecessor with correct distances is rejected;
either correct tie is accepted. These are local synthetic observations.

```sh
python -B predecessor_witness_replay.py --summary
```

Captured result digests: [1.17.0](predecessor-witness-117-summary.json),
[1.18.1](predecessor-witness-118-summary.json).
