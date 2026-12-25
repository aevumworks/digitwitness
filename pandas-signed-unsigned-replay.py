"""Actual pandas concat: individually exact signed/unsigned IDs may be rounded."""
import csv
from decimal import Decimal
from io import StringIO
import json
import pandas as pd


def compare(source, frame):
    after = {row["row"]: int(Decimal(row["id"]))
             for row in csv.DictReader(StringIO(frame.to_csv(index=False)))}
    if len(after) != len(frame) or source.keys() != after.keys():
        raise ValueError("row labels changed")
    # Scalars are compared separately from the serialized decimal values.
    in_memory = dict(zip(frame["row"], (int(Decimal(str(v))) if isinstance(v, str)
                                       else int(v) for v in frame["id"])))
    return {"rows": len(after), "dtype": str(frame["id"].dtype),
            "distinct_ids": len(set(after.values())),
            "changed_in_memory": sorted(k for k,v in in_memory.items() if v != source[k]),
            "changed_in_csv": sorted(k for k,v in after.items() if v != source[k])}


def replay():
    source = {"a":9007199254740992,"b":9007199254740993,
              "c":9007199254740995,"d":9223372036854775809}
    signed = pd.DataFrame({"row":["a","b"],"id":pd.Series([source["a"],source["b"]],dtype="int64")})
    unsigned = pd.DataFrame({"row":["c","d"],"id":pd.Series([source["c"],source["d"]],dtype="uint64")})
    concat = lambda a,b: pd.concat([a,b],ignore_index=True)
    original = {**dict(zip(signed["row"],map(int,signed["id"]))),
                **dict(zip(unsigned["row"],map(int,unsigned["id"])))}
    if original != source:
        raise ValueError("fixture not exact before concat")
    merged = concat(signed,unsigned)
    cases = {
        "mixed_native": compare(source,merged),
        "mixed_nullable": compare(source,concat(signed.astype({"id":"Int64"}),unsigned.astype({"id":"UInt64"}))),
        "late_text": compare(source,merged.astype({"id":"string"})),
        "text_before": compare(source,concat(signed.astype({"id":"string"}),unsigned.astype({"id":"string"}))),
        "unsigned_before_positive_only": compare(source,concat(signed.astype({"id":"uint64"}),unsigned)),
    }
    negative = signed.copy()
    negative.loc[0,"id"] = -1
    neg_source = {**source,"a":-1}
    cases["unsigned_cast_with_negative"] = compare(neg_source,concat(negative.astype({"id":"uint64"}),unsigned))
    cases["text_before_with_negative"] = compare(neg_source,concat(negative.astype({"id":"string"}),unsigned.astype({"id":"string"})))
    return {"pandas":pd.__version__,"cases":cases}


if __name__ == "__main__":
    print(json.dumps(replay(),indent=2))
