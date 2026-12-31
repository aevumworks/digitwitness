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
