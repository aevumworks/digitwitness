# Verify integer minimum-cost flow using residual potentials

A feasible workflow allocation can still be more expensive than necessary.
This receiver checks a supplied finite directed integer flow against
explicit node demands, per-edge capacity/cost and a complete integer
potential vector. Demand convention is inflow minus outflow. For each
residual forward arc (unsaturated capacity) it checks reduced cost
c+p[u]-p[v] >= 0. A used edge also contributes a reverse residual arc
with cost -c. Reverse and forward arcs remain distinct even with
antiparallel input edges.

If conservation and capacities hold and every residual reduced cost is
nonnegative, there is no negative residual cycle, so the feasible flow
is minimum-cost under the approved graph. The reported cost must also
equal the exact Python integer sum of edge cost times flow.
The optional derive helper obtains potentials using bounded Bellman-Ford
relaxation over the residual arcs or refuses a negative cycle. The
receiver only verifies a supplied certificate and does not run a solver.
The mathematical certificate is established, not a new optimization theorem.

Two actual NetworkX releases (3.6.1 and 3.7) ran network_simplex and
capacity_scaling on twelve small synthetic graphs each. All 48 solutions
pass the independent exhaustive feasible-flow cost minimum and certificate.
Controls include negative finite-cost cycles, antiparallel edges, a
feasible but expensive route, and an exact optimum 9,007,199,254,740,994
above binary64's safe integer range. An independent disconnected negative
residual cycle test rejects the zero flow even though all demands are met.

```sh
python -S mincost_certificate.py mincost-demo/approved.json mincost-demo/certificate.json --sha256 APPROVED
python -S mincost_certificate.py mincost-demo/approved.json mincost-demo/wrong-cost.json --sha256 APPROVED
python -S -B -m unittest test_mincost_certificate
```

The first accepts the actual solver certificate; the second rejects a
changed claimed cost. The scope is finite integer capacities/costs/demands,
unique directed edges without self-loops, explicit complete rosters, no
floating-point rounding before verification. Negative weights are ordinary
synthetic objective costs. This is not a scheduling model, production
performance benchmark, or arbitrary constraint optimization solver.

Demo approved SHA-256: `fcef635b93a207ec0889e14e8ad4dbc352b9d8afc0d248b0a7e3d2180bedecdb`.
