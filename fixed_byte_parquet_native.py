"""Actual Arrow -> Parquet -> Arrow readback of invented fixed-width records."""
import json
from pathlib import Path
import tempfile
import numpy as np
import pyarrow as pa
import pyarrow.parquet as pq
from fixed_byte_roster import physical
from fixed_byte_parquet import inspect


def study():
    rows=[]
    with tempfile.TemporaryDirectory(prefix="fixed-byte-") as td:
        d=Path(td)
        for width in (4,8,16):
            raw=[b"A".ljust(width,b"\0"),b"B\0C".ljust(width,b"\0"),b"\0"*width,b"\xff"*width]
            values=np.frombuffer(b"".join(raw),dtype=f"S{width}").copy()
            ids=[f"r{i}" for i in range(len(raw))]
            plan={"width":width,"records":{key:b.hex() for key,b in zip(ids,raw)}}
            options=[
                ("numpy-infer",lambda:pa.array(values)),
                ("list-infer",lambda:pa.array(values.tolist())),
                ("numpy-fixed",lambda:pa.array(values,type=pa.binary(width))),
                ("padded-fixed",lambda:pa.array([physical(v,width) for v in values.tolist()],type=pa.binary(width))),
            ]
            for mode,make in options:
                column=make()
                table=pa.table({"row_id":pa.array(ids,type=pa.string()),"binary_record":column})
                path=d/f"{width}-{mode}.parquet"
                pq.write_table(table,path)
                actual=inspect(plan,path)
                readback=pq.read_table(path)
                rows.append({"width":width,"mode":mode,"schema":str(readback.schema.field("binary_record").type),
                             "r1_observed_hex":readback["binary_record"][1].as_py().hex(),"receipt":actual})
    return {"version":pa.__version__,"rows":rows}


if __name__=="__main__":
    print(json.dumps(study(),sort_keys=True,indent=2))
