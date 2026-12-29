"""Actual marimo table manager comparison with explicit safe scalar projection."""
import datetime as dt
from decimal import Decimal
from uuid import UUID
import json
import importlib.metadata as md
import pandas as pd
import polars as pl
import narwhals as nw
from marimo._plugins.ui._impl.tables.utils import get_table_manager
from scalar_table_search import display_scalar,select

def ids(manager):
    if isinstance(manager.data,list):return [str(r["id"]) for r in manager.data]
    return [str(v) for v in nw.from_native(manager.data)["id"].to_list()]

def replay():
    rows=[
      {"id":"r1","date":dt.date(2024,1,5),"amount":Decimal("19.99"),"uuid":UUID("00000000-0000-4000-8000-000000000001")},
      {"id":"r2","date":dt.date(2023,7,1),"amount":Decimal("5.00"),"uuid":UUID("00000000-0000-4000-8000-000000000002")},
      {"id":"r3","date":dt.date(2024,3,9),"amount":Decimal("42.50"),"uuid":None},
      {"id":"r4","date":None,"amount":None,"uuid":None},
    ]
    columns=["date","amount","uuid"]
    projected=[{"id":r["id"],**{k:display_scalar(r[k]) for k in columns}} for r in rows]
    table=pd.DataFrame(rows)
    # Polars has no native UUID type in this fixture; use explicitly projected
    # UUID text; leave actual decimal and date types intact.
    polar=pl.DataFrame([dict(r,uuid=display_scalar(r["uuid"])) for r in rows])
    results=[]
    for q in ("2024","19.99","19x99","000000000002","42.50","none","nan","2023-07"):
        plan={"query":q,"columns":columns,"rows":[{"id":r["id"],"display":[r[k] for k in columns]} for r in projected]}
        expected=select(plan)
        native={}
        for name,data in (("pandas",table),("polars",polar),("records",rows),("projected_pandas",pd.DataFrame(projected))):
            try:native[name]=ids(get_table_manager(data).search(q))
            except (TypeError,ValueError,NotImplementedError) as exc:native[name]={"unavailable":type(exc).__name__}
        results.append({"query":q,"expected":expected,"native":native})
    return {"marimo":md.version("marimo"),"narwhals":md.version("narwhals"),"pandas":pd.__version__,"polars":pl.__version__,"cases":results}
if __name__=="__main__":print(json.dumps(replay(),sort_keys=True,indent=2))
