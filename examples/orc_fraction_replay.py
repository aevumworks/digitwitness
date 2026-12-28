import datetime as dt
from zoneinfo import ZoneInfo
import io
import json
import pyarrow as pa
import pyarrow.orc as po
import pyorc
from orc_fraction_receipt import audit

EPOCH = dt.datetime(1970,1,1,tzinfo=dt.timezone.utc)


def replay():
    vals=[-171327476500000,-1000001,-1000000,-999999,-500000,-1,0,1,500000,999999,1000000,171327476500000]
    rows=[]
    for value in vals:
        for writer in ("arrow","pyorc"):
            f=io.BytesIO()
            if writer=="arrow":
                po.write_table(pa.table({"t":pa.array([value],type=pa.timestamp("us"))}), f, compression="uncompressed")
            else:
                w=pyorc.Writer(f,"struct<t:timestamp>", compression=pyorc.CompressionKind.NONE, timezone=ZoneInfo("UTC"))
                w.write((EPOCH+dt.timedelta(microseconds=value),))
                w.close()
            raw=f.getvalue()
            arrow=po.read_table(io.BytesIO(raw)).column(0).cast(pa.int64()).to_pylist()[0]//1000
            other=(list(pyorc.Reader(io.BytesIO(raw),timezone=ZoneInfo("UTC")))[0][0]-EPOCH)//dt.timedelta(microseconds=1)
            rows.append(dict(writer=writer,value_us=value,arrow_us=arrow,pyorc_us=other,arrow_exact=arrow==value,pyorc_exact=other==value,**audit(raw)))
    controls=[]
    for name, table, compression in (
        ("compressed",pa.table({"t":pa.array([1],type=pa.timestamp("us"))}),"zlib"),
        ("null",pa.table({"t":pa.array([None,1],type=pa.timestamp("us"))}),"uncompressed"),
        ("two_columns",pa.table({"t":pa.array([1],type=pa.timestamp("us")), "id":[1]}),"uncompressed"),
        ("repeated_positive",pa.table({"t":pa.array([500000]*5,type=pa.timestamp("us"))}),"uncompressed"),
        ("repeated_negative",pa.table({"t":pa.array([-500000]*5,type=pa.timestamp("us"))}),"uncompressed"),
    ):
        f=io.BytesIO()
        po.write_table(table,f,compression=compression)
        try:
            verdict=audit(f.getvalue())
        except ValueError:
            verdict={"unsupported":True}
        controls.append({"name":name,**verdict})
    assert all(c.get("unsupported") for c in controls[:3])
    assert controls[3]["accepted"] and controls[3]["rows"]==5
    assert controls[4]["invalid_fractions"]==5
    return {"controls":controls,"pyarrow":pa.__version__,"pyorc":pyorc.__version__,"files":len(rows),"invalid":sum(not x["accepted"] for x in rows),"rows":rows}


if __name__=="__main__":
    print(json.dumps(replay(),sort_keys=True,indent=2))
