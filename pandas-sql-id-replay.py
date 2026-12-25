"""Compare actual SQLite INTEGER values before/after pandas SQL materialization."""
import csv
from decimal import Decimal
from io import StringIO
import json
import sqlite3
import warnings
import pandas as pd

SOURCE={"a":2**53,"b":2**53+1,"c":None,"d":2**53+2}


def integer(value):
    if pd.isna(value):return None
    if isinstance(value,str):return int(Decimal(value))
    return int(value)


def inspect(frame):
    values={r:integer(v) for r,v in zip(frame["row_id"],frame["id"])}
    if len(values)!=len(frame):raise ValueError("duplicate row key")
    return {"dtype":str(frame["id"].dtype),
            "distinct_nonmissing":len({v for v in values.values() if v is not None}),
            "changed_labels":sorted(k for k,v in values.items() if v!=SOURCE[k])}


def replay():
    with sqlite3.connect(":memory:") as con:
        con.execute("create table source (row_id text primary key, id integer)")
        con.executemany("insert into source values (?,?)",SOURCE.items())
        sql="select row_id,id from source order by row_id"
        if dict(con.execute(sql))!=SOURCE:raise ValueError("SQLite source mismatch")
        cases={}
        configurations={
            "default_full":(sql,None,{}),
            "no_float_coercion_full":(sql,None,{"coerce_float":False}),
            "no_float_coercion_Int64":(sql,None,{"coerce_float":False,"dtype":{"id":"Int64"}}),
            "explicit_string_full":(sql,None,{"dtype":{"id":"string"}}),
            "nullable_backend_with_dtype":(sql,None,{"dtype_backend":"numpy_nullable","dtype":{"id":"Int64"}}),
            "default_in_two_chunks":(sql,2,{}),
            "explicit_Int64_full":(sql,None,{"dtype":{"id":"Int64"}}),
            "explicit_Int64_in_two_chunks":(sql,2,{"dtype":{"id":"Int64"}}),
            "nullable_backend_full":(sql,None,{"dtype_backend":"numpy_nullable"}),
            "nullable_backend_in_two_chunks":(sql,2,{"dtype_backend":"numpy_nullable"}),
            "sql_text_projection":("select row_id,cast(id as text) as id from source order by row_id",None,{}),
        }
        try:import pyarrow
        except ImportError:pass
        else:configurations["arrow_backend_full"]=(sql,None,{"dtype_backend":"pyarrow"})
        for label,(query,size,kwargs) in configurations.items():
            with warnings.catch_warnings():
                warnings.simplefilter("ignore",FutureWarning)
                chunks=list(pd.read_sql_query(query,con,chunksize=size,**kwargs)) if size else [pd.read_sql_query(query,con,**kwargs)]
                frame=pd.concat(chunks,ignore_index=True) if size else chunks[0]
            report=inspect(frame)
            exact_csv={r["row_id"]:None if not r["id"] else int(Decimal(r["id"]))
                       for r in csv.DictReader(StringIO(frame.to_csv(index=False)))}
            if exact_csv.keys()!=SOURCE.keys():raise ValueError("CSV row membership changed")
            report["chunk_observations"]=[inspect(c) for c in chunks]
            report["changed_csv_labels"]=sorted(k for k,v in exact_csv.items() if SOURCE[k]!=v)
            cases[label]=report
        return {"pandas":pd.__version__,"sqlite":sqlite3.sqlite_version,"cases":cases}


if __name__=="__main__":
    print(json.dumps(replay(),indent=2))
