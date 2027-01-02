# Task assignment acceptance: finish more tasks before optimizing cost

A low total cost alone is not evidence that a batch assigned as many eligible tasks as possible. In the illustrative fixture, a greedy worker choice assigns only one task: flexible work takes the only slot that specialist work can use. The optimal roster moves the flexible task to B and the specialist task to A, completes two tasks at cost 4, and records the task with no eligible worker as unassigned.

This is a bounded static bipartite assignment, not a live scheduler: each task takes one slot; explicit worker capacities count interchangeable slots; eligibility and integer costs are externally provided. Costs can be negative. There are no resource dependencies, durations, fairness policies, model-quality claims, or actual dispatches.

The verifier compiles the approved roster, verifies a maximum-flow/minimum-cut certificate, then checks feasible flow and nonnegative residual reduced costs at that cardinality. Finally it compares the delivered assignment to the certified eligible edges. The two objectives are separate; no arbitrary big-M scalar or floating point weight conversion is required.

Run from the checkout using Python, without installing anything:

```sh
python -S assignment_certificate.py assignment-demo/plan.json assignment-demo/certificate.json --sha256 3366635a910799cee6cd274d1133ca45db3d2b3b400c27bc6e3bea56d62943c2
```

Exit 0 accepts, 1 rejects a validly structured contradictory receipt, 2 rejects malformed or unavailable evidence. A certificate is normally obtained from a producer and an independent trusted owner supplies the approved plan digest. Alternative assignments of equal objective are legitimate with matching certificates. This verifies delivery, not the accuracy of the costs or eligibility declarations.

## Evidence

Two actual NetworkX releases, 3.6.1 and 3.7, each ran 52 invented rosters (including empty, zero slots, competing jobs and costs above 2^53) through network_simplex and capacity_scaling, giving 208 actual observations. An independent exhaustive enumeration of assignments checked the pair of objectives for every case. All matched; this is a composition of established graph optimization certificates, not a novel solver or a benchmark of real agents.

For optional replay, install one of those NetworkX versions in an isolated environment and run `python assignment_native.py`. The committed observations summarize objectives and acceptance rather than requiring arbitrary tie-breaking to be identical. The standard-library tests reject an incorrect projection, cardinality, claimed cost, dual and worker capacity.

## Produce and verify a new assignment without installing dependencies

Download [assignment-kit.pyz](assignment-demo/assignment-kit.pyz) (6,760 bytes, SHA-256 `127be208f17aa990c75f2636e6fdfdfdaadcc482d6991f93c3e310e0b2f3a2f4`) and [plan.json](assignment-demo/plan.json), in a clean directory. Open a shell and run:

```sh
python -S assignment-kit.pyz solve plan.json --sha256 3366635a910799cee6cd274d1133ca45db3d2b3b400c27bc6e3bea56d62943c2 > certificate.json
python -S assignment-kit.pyz check plan.json certificate.json --sha256 3366635a910799cee6cd274d1133ca45db3d2b3b400c27bc6e3bea56d62943c2
```

Use a new output filename (shell redirection can overwrite). On Windows PowerShell, use PowerShell 7.4+ or save the stdout as UTF-8 without BOM; Windows CI exercises the binary stdout through Python. Nothing is dispatched, no model is called. The producer is intentionally bounded to 128 tasks, 64 workers, 4,096 eligibility edges. The verifier retains the larger input bounds from above.

The producer uses successive unit augmentations along exact integer shortest residual paths. The independently checkable cut and reduced-cost certificates prove its final objective pair; it is not a high-performance general scheduler. For real workload costs, independently approve the roster first, then review the receipt separately. In 116 actual comparisons (58 per pinned NetworkX version), objectives agreed, including six 128-task / 64-worker synthetic rosters per version. The 250 additional independently enumerated random small rosters matched as well. The detached archive passes both positive and intentionally wrong projection/digest controls. Build source is `build_assignment_kit.py`; direct downloads are pinned by the hash above.
