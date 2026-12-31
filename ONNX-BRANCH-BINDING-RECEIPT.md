# ONNX branch lexical binding receipt

Renaming identifiers is not only text substitution: a branch must still refer to the intended declaration after a prefix is added. A graph checker can accept a graph whose operand name now resolves to a different declaration. This narrow receipt checks the intended bindings and signed scalar outputs for a synthetic two-branch If with two outer integer inputs and two outer initializers, and an ordered Sub operation in each branch.

Approve the original declarations, their values, ordered branch references, prefix and node-name policy. Capture the actual transformed model's graph input names, initializer names, both branches' real input names, three node names, checker status and actual two branch outputs (null when no evaluation is possible). The independent reviewer computes the expected prefixed binding and the original two arithmetic results. A checker pass alone cannot constitute semantic acceptance.

```sh
python -S -B onnx_branch_binding_receipt.py plan.json observed.json --plan-sha256 APPROVED_SHA256
python -S -B -m unittest test_onnx_branch_binding_receipt
```

Exit 0 match, 1 difference, 2 invalid evidence. Scope: the specified synthetic two-branch subtraction graph, small explicit names, bounded integer inputs, no local shadowing or arbitrary nested graph interpretation. The reviewer does not transform an existing model or claim general ONNX verification.

## Native experiment

ONNX 1.23.0 and 1.24.0 each verified 48 actual prefix transformations of synthetic graphs (two original initializer-naming schemes, two prefixes, both node-name flags, reversed/nonreversed subtractions, three input pairs). Original graphs were checked and evaluated first. Per version 42 transformed graphs failed native checking and were not executed; six checker-valid transformations changed the actual result. The independent binding receipt detected all 48 differences. Forty-eight independently authored expected graphs, constructed with the explicit approved bindings rather than modifying candidate output, passed every receipt in each version. This is bounded ordinary graph semantics, not a general repair or new model evaluation capability.

Motivated by [ONNX #9233](https://github.com/onnx/onnx/issues/9233) and [#9240](https://github.com/onnx/onnx/issues/9240). No upstream changes were made.

```sh
python -m pip install onnx==1.24.0 numpy==2.3.5 protobuf==7.37.1
python -B onnx_branch_binding_replay.py
```

The pinned captures include actual checker-valid semantic discrepancies plus invalid-graph controls; no external models or services are involved.
