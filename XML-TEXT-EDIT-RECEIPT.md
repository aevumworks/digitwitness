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
