# A distance threshold applies to every descendant of a merge

[scikit-learn #35911](https://github.com/scikit-learn/scikit-learn/issues/35911)
reports that Ward clustering with constrained connectivity can
retain a merge at or above a distance threshold. The reporter
is interested in a fix and the issue awaits triage. This is an
independent acceptance tool, not a competing upstream patch.

The experiment fits each of 24 small integer point rosters
with and without adjacent-point chain connectivity, plus four
three-point chain controls. Each of 52 designs is fitted at five
ordinary thresholds. In both native scikit-learn 1.8.0 and 1.10.0:

- 260 complete fitted trees and label rosters were compared.
- 14 constrained cases disagree with the independent strict cut.
- All 120 unconstrained cases agree.
- All 14 divergences have incorrect cluster counts; the gate
  also detects same-count incorrect membership.

The independent check consumes the full **observed** merge tree,
its scalar distances, the threshold, and the observed leaf labels.
It treats a merge as admissible only when every distance in its
subtree is strictly below the threshold. Otherwise it splits and
recurses into its children. It validates that each child occurs
once and that the tree is complete, then compares leaf partitions,
not arbitrary numeric cluster IDs.

```sh
python -S -B hierarchy_cut_receipt.py hierarchy-cut-example.json
python -S -B -m unittest test_hierarchy_cut_receipt
```

The captured example exits 1. An arbitrary relabeling of the same
partition passes; an equal-size wrong partition does not. Exit 2
means malformed or unsupported input. Input is a complete binary
tree with `n` leaves numbered 0..n-1, `children` in merge order,
`distances`, a declared `threshold`, and `labels` in leaf order.
Distances are interpreted as finite nonnegative decimal numbers.
No external library is needed; the leaf roster is bounded to 4096.

This is a strict descendant-cut policy, not a general clustering
quality metric. It does not independently verify that upstream
Ward distances, tree construction, or a different threshold policy
are mathematically correct. No production data is used.

Native replay: `OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python -B hierarchy_cut_native.py`.
Both versions use NumPy 2.3.5, SciPy 1.17.0, joblib 1.5.3,
threadpoolctl 3.6.0.
[1.8.0 capture](hierarchy-cut-180-observed.json) ·
[1.10.0 capture](hierarchy-cut-1100-observed.json).
