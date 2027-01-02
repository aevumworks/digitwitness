# Check a maximum-flow result without trusting the solver's reported total

A maximum-flow output admits an independent optimality certificate:
a feasible flow and a source-side cut with equal value. A result's
claimed total alone cannot establish conservation or capacity feasibility.
For an explicit directed graph with nonnegative integer capacities,
this receiver verifies each directed edge's complete flow roster, exact
bounds, conservation at every vertex, source/sink net value, terminal
partition, and exact capacity of edges leaving the cut. The max-flow
min-cut theorem then certifies optimality if the feasible value equals
the cut. This is an established mathematical certificate, not a new
flow solver. Antiparallel directed edges remain distinct. Self-loops,
parallel edges and noninteger/unbounded capacities are outside the contract.

Two real NetworkX releases (3.6.1 and 3.7) ran five algorithms
(edmonds_karp, shortest_augmenting_path, preflow_push, dinitz,
boykov_kolmogorov) on twelve small synthetic graphs per release.
All 120 native flow/cut pairs passed exact acceptance and a separate
exhaustive enumeration of cuts. Cases include asymmetric reciprocal
arcs, no path to the sink, zero capacities and an exact optimum
18,014,398,509,481,988 above the binary64 safe integer range.
This is a small correctness qualification, not a speed benchmark.
Multiple optimal flow or cut choices are permitted.

Download or clone the fixed example and try without NetworkX:

```sh
python -S maxflow_certificate.py maxflow-demo/approved.json maxflow-demo/certificate.json --sha256 APPROVED
python -S maxflow_certificate.py maxflow-demo/approved.json maxflow-demo/wrong-certificate.json --sha256 APPROVED
```

The first accepts the actual native certificate, the second refuses a
changed edge even though its declared total is unchanged. Additional
controls refuse incomplete edge rosters, wrong partition, over-capacity
and feasible-but-suboptimal flow. The declared source graph has its
own SHA-256 pin. Receipt code uses only Python integer arithmetic and
the standard library; do not round integer tokens through binary64
before passing them to the verifier.

```sh
python -S -B -m unittest test_maxflow_certificate
python -m pip install networkx==3.7
python maxflow_native.py
```

Demo approved SHA-256: `49df1c56975758db3bd727d46ace3484e6399d79b02acf551855a10740653ac2`.

A fresh replay can select a different valid maximum flow or minimum cut
for the same graph. The native CI therefore checks the complete
case/algorithm roster, exact independently enumerated optimum and every
returned certificate, not byte identity of nonunique optimal solutions.
