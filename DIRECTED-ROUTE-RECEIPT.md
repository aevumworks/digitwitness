# Directed route acceptance

A path may have legal edges but report the wrong cost; a plausible
quoted cost can also hide a nonoptimal route. [NetworkX issue #9214](https://github.com/networkx/networkx/issues/9214)
describes target-only queries misapplying asymmetric callable weights.

Real NetworkX 3.6.1, Python 3.12, 8 invented complete directed graphs,
94 ordered nontrivial source/target pairs, three modes, 282 observed
path-and-length pairs:

| Query | Rejected pairs | Reported cost differs from actual path | Nonoptimal route |
|---|---:|---:|---:|
| Explicit source and target, callback | 0 | 0 | 0 |
| Target-only, callback | 86 | 84 | 37 |
| Target-only, explicit cost attribute | 0 | 0 | 0 |

Counts overlap: the independent receiver checks the actual path's
directed edge sum, the reported cost, and the exact optimum separately.
The reference Dijkstra distances are cross-checked with Bellman-Ford.
The experiment uses public NetworkX source (not a live routing service).
It does not claim all callable weights fail or all attribute queries
are correct.

```sh
python -S -B -m unittest test_directed_route_receipt
# Optional native replay:
python -m pip install networkx==3.6.1
python -B directed_route_replay.py > actual.json
```

Approve a JSON object with graph, source, target (zero-based indices),
using square bounded nonnegative integer adjacency, zero meaning no
edge. Compare a separate delivered object with path (ordered vertex
list, or null if unreachable) and cost (integer or null). Equal-cost
alternate legal paths pass without enforcing tie-break identity.

```sh
python -S -B directed_route_receipt.py plan.json delivered.json --require-plan-sha256 APPROVED_PLAN_SHA256
```

Exit 0 matches, 1 differs, 2 unavailable. No files are modified.
Negative, fractional or zero-weight edges, multigraph edge identity
and actual road/network routing are not covered.

## Batch delivery and shared graph calculation

A single accepted route does not prove that a batch delivered every
requested route. With `--batch`, approve one graph and an ordered roster
of unique query IDs, source, target; supply an array of delivered rows
with ID, path and cost. Reordering the delivery is permitted; missing,
extra or duplicate IDs fail rather than allowing a delivered row to
stand in for another route.

Example fictional approval:
```json
{"graph":[[0,2],[3,0]],"queries":[{"id":"trip-a","source":0,"target":1},{"id":"trip-b","source":1,"target":0}]}
```
Delivery:
```json
[{"id":"trip-b","path":[1,0],"cost":3},{"id":"trip-a","path":[0,1],"cost":2}]
```
```sh
python -S -B directed_route_receipt.py plan.json delivered.json --require-plan-sha256 APPROVED_PLAN_SHA256 --batch
python -S -B -m unittest test_directed_route_batch
python -S -B benchmark_directed_route_batch.py
```

The receiver computes the graph's exact distance matrix once, then
checks each submitted route against that same independently approved
matrix. Batch tests check every one of the 282 captured real NetworkX
outputs against the original per-query verdict (86 rejected, unchanged),
as well as missing, duplicate and extra queries. The synthetic
40-vertex/128-query benchmark compares complete ordered reports
against the repeated per-query calculation, not just timings;
actual speed depends on graph and batch size. No real routing data
or service is involved.
