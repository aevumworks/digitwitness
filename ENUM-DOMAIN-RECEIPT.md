# Returned enum labels can remain correct while their domain changes

[SQLAlchemy #13888](https://github.com/sqlalchemy/sqlalchemy/issues/13888) concerns distinct Enum types that can share a compiled statement cache entry. Maintainers have proposed fixes for the main and 2.0 branches. This is a read-only application-boundary receipt, not a duplicate upstream fix.

An approved roster has ordered unique query IDs, stable application domain IDs, and member labels. Capture the **actual** returned domain from the result object's class using an independently trusted class→domain registry, not the requested type; capture the member name separately. For example:

```json
[{"query_id":"q0","domain":"order-status","member":"open"},{"query_id":"q1","domain":"ticket-status","member":"open"}]
```

The observed JSON uses the same shape, with both `domain` and `member` null for an explicitly unavailable result. The verifier reports missing or extra queries, changed order, domain mismatches and label mismatches separately. Duplicate query IDs or malformed observations are unavailable evidence. It does not inspect internal SQL cache keys or infer domains from member names; the application must provide stable independent domain registration. No SQL runs in the verifier.

```sh
python -S -B enum_domain_receipt.py plan.json actual.json --plan-sha256 APPROVED_SHA256
python -S -B -m unittest test_enum_domain_receipt
```

Exit 0 exact, 1 discrepancy, 2 evidence unavailable. No file is changed.

Actual SQLAlchemy 2.0.59 and 2.1.10, local in-memory SQLite only, each ran 36 cases (six class orders × three label sequences × cache enabled/disabled), each six scalar selects. The member labels matched in all 216 queries per version, but 72 of 108 cache-enabled results carried the wrong enum domain. All 108 cache-disabled controls matched. The exercise uses invented types and constant literals; this is not a measurement of ordinary table-based ORM workloads or a claim about remote PostgreSQL execution, authentication, authorization or security.

```sh
python -m pip install SQLAlchemy==2.1.10
python -B enum_domain_native.py
```

[2.0.59 capture](enum-domain-2059.json), [2.1.10 capture](enum-domain-2110.json).
