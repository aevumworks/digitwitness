"""Native synthetic Parquet footer-only pruning experiment (no private data)."""
import hashlib
import io
import json
from pathlib import Path
import struct
import tempfile

import pyarrow as pa
import pyarrow.parquet as pq
from parquet_int64_stats_receipt import review

VALUES=[1000000000007,1000000000019,2000000000031,2000000000043,3000000000059,3000000000071]
THRESHOLD=2000000000000


def make(values=VALUES,write_statistics=True):
    out=io.BytesIO()
    pq.write_table(pa.table({"value":pa.array(values,pa.int64())}),out,row_group_size=2,write_statistics=write_statistics,compression="NONE")
    return out.getvalue()


def changed_footer(raw, pairs):
    n=int.from_bytes(raw[-8:-4],"little")
    start=len(raw)-8-n
    footer=raw[start:-8]
    for old,new in pairs:
        oldb,newb=struct.pack("<q",old),struct.pack("<q",new)
        # The native writer explicitly has two min/max copies of each
        # unique selected value in this controlled fixture. Refuse any
        # other layout rather than mutate an unrelated production field.
        if footer.count(oldb)!=2:
            raise ValueError("unexpected fixture footer encoding")
        footer=footer.replace(oldb,newb)
    result=raw[:start]+footer+raw[-8:]
    if len(result)!=len(raw) or result[:start]!=raw[:start]:
        raise ValueError("fixture payload changed")
    return result


def run():
    original=make()
    wrong=changed_footer(original,[(VALUES[2],1000000000031),(VALUES[3],1000000000043)])
    wide=changed_footer(original,[(VALUES[2],1000000000031),(VALUES[3],4000000000043)])
    out={}
    for kind,raw in (("original",original),("wrong",wrong),("wider",wide)):
        full=pq.ParquetFile(pa.BufferReader(raw)).read()["value"].to_pylist()
        filtered=pq.read_table(pa.BufferReader(raw),filters=[("value",">",THRESHOLD)])["value"].to_pylist()
        expected=[x for x in full if x>THRESHOLD]
        receipt=review(raw,"value",hashlib.sha256(raw).hexdigest())
        if full!=VALUES:
            raise ValueError("decoded payload differs")
        out[kind]={"full_count":len(full),"filtered_count":len(filtered),"expected_count":len(expected),
                   "query_matches":filtered==expected,"receipt_matches":receipt["matched"],
                   "failed_groups":[r["row_group"] for r in receipt["row_groups"] if r["bounds"]=="mismatch"]}
    if [(out[k]["query_matches"],out[k]["receipt_matches"]) for k in ("original","wrong","wider")]!=[(True,True),(False,False),(True,True)]:
        raise ValueError("unexpected pruning comparison")
    return out


if __name__=="__main__":
    print(json.dumps({"pyarrow":pa.__version__,"cases":run()},sort_keys=True))
