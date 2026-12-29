"""Native exact UINT64 bounds and null-count pruning controls."""
import hashlib
import io
import json
import struct

import pyarrow as pa
import pyarrow.dataset as ds
import pyarrow.parquet as pq
from parquet_int64_stats_receipt import review

UINT=[7,19,2**63+31,2**63+43,2**64-59,2**64-41]
NULL=[7,19,None,2000000000031,59,71]


def serialize(values,dtype):
    out=io.BytesIO()
    pq.write_table(pa.table({"value":pa.array(values,dtype)}),out,row_group_size=2,
                   write_statistics=True,compression="NONE")
    return out.getvalue()


def footer_replace(raw,replacements):
    n=int.from_bytes(raw[-8:-4],"little")
    start=len(raw)-8-n
    footer=raw[start:-8]
    for old,new in replacements:
        if len(old)!=len(new) or footer.count(old)!=1:
            raise ValueError("unexpected controlled metadata encoding")
        footer=footer.replace(old,new)
    return raw[:start]+footer+raw[-8:]


def uint_fixture():
    raw=serialize(UINT,pa.uint64())
    wrong=footer_replace(raw,[(struct.pack("<Q",UINT[2]),struct.pack("<Q",31)),
                               (struct.pack("<Q",UINT[3]),struct.pack("<Q",43))])
    return raw,wrong


def null_fixture():
    raw=serialize(NULL,pa.int64())
    value=struct.pack("<q",NULL[3])
    # Controlled Compact Thrift Stats field 3 (zigzag i64 null_count=1)
    # between unique min/max values; replace only the one-byte count.
    old=value+b"\x16\x02\x28\x08"+value
    new=value+b"\x16\x00\x28\x08"+value
    return raw,footer_replace(raw,[(old,new)])


def run():
    results={}
    for kind,pair,values,filter_expression in (
        ("uint",uint_fixture(),UINT,ds.field("value")>pa.scalar(2**63,pa.uint64())),
        ("null",null_fixture(),NULL,ds.field("value").is_null()),
    ):
        for label,raw in zip(("original","wrong"),pair):
            full=pq.ParquetFile(pa.BufferReader(raw)).read()["value"].to_pylist()
            filtered=pq.read_table(pa.BufferReader(raw),filters=filter_expression)["value"].to_pylist()
            expected=[v for v in values if v is None] if kind=="null" else [v for v in values if v>2**63]
            receipt=review(raw,"value",hashlib.sha256(raw).hexdigest())
            if full!=values or (filtered==expected)!=(label=="original") or receipt["matched"]!=(label=="original"):
                raise ValueError("unexpected native pruning result")
            results[kind+"_"+label]={"full_count":len(full),"filtered_count":len(filtered),"expected_count":len(expected),
                                    "matches":receipt["matched"],
                                    "bounds_mismatch":[x["row_group"] for x in receipt["row_groups"] if x["bounds"]=="mismatch"],
                                    "null_mismatch":[x["row_group"] for x in receipt["row_groups"] if x["null_count_matched"] is False]}
    return results


if __name__=="__main__":
    print(json.dumps({"pyarrow":pa.__version__,"cases":run()},sort_keys=True))
