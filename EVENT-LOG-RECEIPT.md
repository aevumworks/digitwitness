# Ordinary event log import receipt

An import may reinterpret heterogeneous JSONL records as a different kind of
data, or turn missing fields into explicit nulls when making a rectangular
table. The receipt accepts a pinned local JSONL source and an exported JSON
array, independently checks unique ordered string IDs, event types and the
selected payload/message object, and compares nested numeric, boolean, string,
array and object values. Findings are reported by row position, without
printing source payloads. Strict mode preserves null versus missing;
`null-is-absent` is an explicit alternative for table reshaping, including
nested object members only (array positions remain exact). This is an
application acceptance check, not a detector of agent traces or a security test.
Other top-level metadata is outside this scope.

```sh
python -S -B event_log_receipt.py events.jsonl imported.json \
  --approved-sha256 SHA256 --field payload --policy strict
```

0 = exact under selected policy, 1 = mismatch, 2 = unavailable/invalid evidence.
Only trusted local JSON files, maximum 4 MiB and 10,000 rows; no import execution
inside the checker. Example source line:
`{"id":"01","type":"JobQueued","payload":{"count":1}}`.
The received array contains the same event record.

## Native evidence

Motivation: [datasets #9435](https://github.com/huggingface/datasets/issues/9435).
Twelve invented three-record logs, two object-field names × three schemas × two
row orders, tested using PyArrow 25.0.1 and 27.0.0. Eight each differ under strict
null membership; all twelve match under explicit null-is-absent.
Datasets 5.2.0 default JSON import succeeds for eight and fails for four;
`parse_agent_traces=False` preserves the declared event identity for all
twelve under null-is-absent. No trace library, remote dataset, or user log was
used. The native program disables hub access and telemetry; it uses a fresh
temporary directory for each run. Replay with `python event_log_native.py`
and `python event_log_native.py datasets` respectively.
