# A zero-length XML replacement must not silently vanish

[CPython #165009](https://github.com/python/cpython/issues/165009)
reports that minidom.replaceData(offset, 0, addition) returns without
inserting text. We replayed actual CPython 3.12.16 through an XML
serialization boundary. Four source strings (ASCII, accented/CJK,
supplementary Unicode, empty), four insertions (including XML special
characters and supplementary Unicode), all code-point offsets
including the end, and counts 0/1/5 produce 144 native and 144 explicit
splice calls.

Native zero-count edits: 24 silent mismatches, 16 rejected boundaries,
8 correct no-op edits. Positive-count native cases: 64 match,
32 reject the end or empty source. All 144 explicit Python splice
controls match independently parsed XML semantic trees. The end
offset is part of **our** declared code-point splice contract, not
a claim about another implementation's UTF-16 offsets.

`review(approved,delivered,pin,path,qname,offset,count,insertion)`
takes independently pinned original UTF-8 XML and an explicit leaf
identified by zero-based child ordinals plus expanded QName.
It calculates expected text using Unicode code-point offset, clamps
count at the end, and independently parses both complete trees with
ElementTree. Expanded tags/attributes, every node's text/tail,
child membership and order must match. Only the intended leaf text
may differ. This is an element-tree semantic policy, not byte
equality, preservation of prefix spelling or XML signatures, full
OOXML editing, or validation of arbitrary document schemas.
DTD, comments, CDATA and processing instructions are outside scope.

```sh
python -S -B -m unittest test_xml_text_edit_receipt
python -S -B xml_text_edit_replay.py
```

The experiment changes synthetic fixtures only.

## Using the read-only CLI

Supply the approved source and a separately approved UTF-8 JSON plan. For example:

```json
{"source_sha256":"<sha256 of approved.xml>","path":[0],"qname":"{urn:test}v","offset":2,"count":0,"insertion":"<&中"}
```

Compute and retain the plan's SHA-256 when approving it, before running the editor.

```sh
python -S -B xml_text_edit_receipt.py approved.xml delivered.xml plan.json --require-plan-sha256 <approved-plan-sha256>
```

Exit 0 = expected tree, 1 = different tree, 2 = invalid/unavailable evidence.
The receipt exposes digests and changed node positions, not text contents.
Duplicate plan keys and unsupported XML are rejected. This does not establish
who approved the digest or guarantee source-byte-preserving edits.
`python -S -B xml_text_edit_cli_replay.py` replays 13 native CLI decisions.
