# Projected-away columns and later same-name bindings

An order's status and its shipment's status are distinct sources even when a query labels both `status`. After dropping the order status, a later comparison must use the shipment status. A successful query, plausible row values, and matching row count aren't sufficient.

The receipt evaluates a small, explicit unique-key contract independently of Polars:

1. Start with orders (one row per signed integer ID) and a left note join (unique note IDs).
2. Retain only the order ID; the earlier status is no longer in scope.
3. Attach the shipment status by left join and wanted expectation by inner join.
4. Keep only non-null matching shipment status and expectation.

Example plan:

```json
{"orders":[{"id":1,"status":7},{"id":2,"status":2}],"notes":[1,2],
 "shipments":[{"id":1,"status":2},{"id":2,"status":7}],
 "wanted":[{"id":1,"expected":7},{"id":2,"expected":7}]}
```

Expected receiver rows: `[[2,7,7]]`. Capture actual result triples (ID, shipment status, expectation). Pin the approved input beforehand:

```sh
python -S -B rebound_column_receipt.py plan.json actual.json --plan-sha256 APPROVED_SHA256
python -S -B -m unittest test_rebound_column_receipt
```

Exit 0 matches row multiset, 1 differs, 2 invalid evidence. The input is bounded, only unique integer keys and nullable signed integer statuses are supported; order is deliberately not a required output invariant. Not a general query parser or a proof of engine optimization correctness.

## Actual local comparison

Polars 2.1.0 and 2.2.0, 216 synthetic plans each, three query paths per plan, **1,296 actual query executions**. Default 2.1.0 matches every plan. Default 2.2.0 differs on 136 of 216 plans, with 124 missing and 40 unexpected rows; 20 wrong results have exactly the expected row count. On both versions, the tested explicit shipment-specific alias and the disabled join-order path match the independent receipt for all 216 plans. This is bounded ordinary data integrity evidence, not a universal optimization guarantee.

Motivated by [Polars #31920](https://github.com/pola-rs/polars/issues/31920); no upstream changes have been made.

```sh
python -m pip install polars==2.2.0
python -B rebound_column_replay.py
```
