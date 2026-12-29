# Identical comparison calls can change outcome with call history

[NumPy issue #33885](https://github.com/numpy/numpy/issues/33885)
reports a mixed Boolean/integer binary comparison and an integer
accumulate with `dtype=bool` interfering with each other. We ran
actual released NumPy 2.3.5 and 2.6.0. The observed behavior is
order-dependent, but we do not claim to have independently traced
the native dispatch-cache implementation.

There are two different intended operations in this controlled profile:

* Pairwise numeric comparison of Boolean 0/1 against the exact integer
  values, including values outside 0 and 1.
* Boolean left-fold accumulation after explicitly converting integers
  to truth values.

They must not share an implicit choice of casting policy.
The small dependency-free Python reference returns the two expected
Boolean vectors. For general NumPy use, the adapter takes the caller's
explicit semantics and forms two distinct same-dtype operations:

```python
from numpy_comparison_order_receipt import expected, explicit_numpy

flags = [True, False, True, False]
numbers = [1, 2, -2, 0]
print(expected("equal", "int32", flags, numbers))
print(explicit_numpy("equal", "int32", flags, numbers))
```

The latter uses a lossless integer cast of Boolean flags for binary
comparison, and Boolean conversion of all integers for accumulation.
The adapter does not alter NumPy dispatch internals, execute a subprocess
per application call, or reproduce arbitrary implicit casting/reduction
semantics. It refuses unsupported operators/dtypes, non-Boolean flag
values, out-of-range integers and inconsistent/empty inputs.

## Experiment

Six comparison ufuncs, four integer dtypes (int8, int32, int64,
uint32), two orders, each isolated in its own process. Each process
runs both operations twice using the native `dtype=bool` override;
it then runs two repetitions of the explicit pair in the same warmed
process. Exact Python integer and Boolean operators independently
determine the intended values. The native Boolean output dtype is
also checked. Boundary values include integer min/max and nonzero
values beyond 1.

| Actual NumPy version | Fresh processes | Native calls | Native match | Native TypeError | Explicit match |
| --- | ---: | ---: | ---: | ---: | ---: |
| 2.3.5 | 48 | 192 | 96 | 96 | 192/192 |
| 2.6.0 | 48 | 192 | 96 | 96 | 192/192 |

All 48 combinations of comparison ufunc, dtype and operation type
had a different outcome depending on which operation ran first.
Every successful native result matched the explicit contract.
The two explicit same-dtype controls retained correct values even
after the native mixed-signature calls. This is a synthetic CPU
compatibility test, not a claim that other NumPy versions or all
ufuncs are affected.

```sh
python -m pip install numpy==2.3.5
python -B examples/numpy-comparison-order-replay.py
python -S -B -m unittest test_numpy_comparison_order_receipt
# Separately repeat with NumPy 2.6.0.
```

Captured detailed results: [2.3.5](examples/numpy-comparison-order-2.3.5.json),
[2.6.0](examples/numpy-comparison-order-2.6.0.json). No upstream issue
or change is submitted.

## Try the actual captured traces without installing NumPy

```sh
python -S -B try_numpy_comparison_order.py
```

The demo reads the committed native and explicit traces and runs the
same actual CLI used for your own capture. Three operation/dtype pairs
and both orders are captured in six fresh processes on each NumPy release.
The explicit operations follow the very same approved order, after the
native calls warmed that process. Each version's six native traces
contain 24 calls, 12 of which return a TypeError; all 24 explicit calls
succeed with the expected Boolean dtype and values. The captured bundles
from the two versions are byte-identical.

The demo executes 19 CLI decisions: six matches, seven mismatches, six
unavailable. Its additional synthetic controls catch a changed Boolean
value, reordered or truncated steps, a numeric 1 masquerading as Boolean,
stale capture, unapproved plan and duplicate JSON keys. Source and
capture bytes are never modified.

For your own captured trace, independently approve the exact source plan
(including operation, integer dtype, Boolean flags, integer values and
operation schedule). Every recorded step must retain its ordinal,
operation, return/error status, output dtype and exact Boolean values
(or null for a TypeError). Use the schema examples in the
[actual captured bundle](examples/numpy-comparison-traces.json).
A captured TypeError is a mismatch of this explicit success contract,
not something to silently retry.

```sh
python -S -B numpy_comparison_order_review.py plan.json trace.json --require-plan-sha256 APPROVED_PLAN_SHA256
```

Exit 0 matches, 1 differs, 2 is unavailable or unsupported. Inputs are
bounded to 2 MiB per file and 128 scheduled steps. The reviewer uses
ordinary Python exact integer and Boolean semantics and does not run
NumPy; it binds recorded identities and checks values. It cannot prove a
trace originated in a particular process or that the producer preserved
call history. Recreate the native evidence using
`python -B examples/numpy-comparison-trace-capture.py` on either release.
