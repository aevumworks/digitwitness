"""Compare selected native Parquet predicates to independent row IDs."""
import itertools
import json
from pathlib import Path
import tempfile

ROWS=[
    {"rid":0,"record":{"id":1},"record.id":9,"group":"a"},
    {"rid":1,"record":{"id":2},"record.id":1,"group":"a"},
    {"rid":2,"record":{"id":None},"record.id":2,"group":"a"},
    {"rid":3,"record":None,"record.id":1,"group":"b"},
    {"rid":4,"record":{"id":1},"record.id":2,"group":"b"},
    {"rid":5,"record":{"id":3},"record.id":1,"group":"b"},
    {"rid":6,"record":{"id":2},"record.id":3,"group":"b"},
    {"rid":7,"record":{"id":3},"record.id":None,"group":"a"},
]


def value(row,field):
    if type(field) is tuple:
        for key in field:
            row=None if row is None else row[key]
        return row
    return row[field]


def expected(rows, predicates):
    ops={"==":lambda v,w:v==w,"!=":lambda v,w:v!=w,">":lambda v,w:v>w,
         "in":lambda v,w:v in w}
    return [r["rid"] for r in rows if all(
        (v:=value(r,f)) is not None and ops[op](v,w) for f,op,w in predicates)]


def replay():
    import pyarrow as pa
    import pyarrow.compute as pc
    import pyarrow.parquet as pq

    schema=pa.schema([("rid",pa.int64()),("record",pa.struct([("id",pa.int64())])),
                      ("record.id",pa.int64()),("group",pa.string())])
    nested=("record","id")
    predicates=[("nested-eq",[(nested,"==",1)]),
                ("nested-ne",[(nested,"!=",2)]),
                ("nested-gt",[(nested,">",1)]),
                ("nested-in",[(nested,"in",[1,3])]),
                ("literal-dot",[("record.id","==",1)]),
                ("nested-first",[(nested,"==",1),("group","==","b")]),
                ("plain-first",[("group","==","b"),(nested,"==",1)]),
                ("two-fields",[(nested,"==",1),("record.id","==",2)])]
    summary={route:{"calls":0,"matches":0,"errors":0,"different":0} for route in ("flat","nested","expression")}
    details=[]
    with tempfile.TemporaryDirectory() as d:
        for size,reverse in itertools.product((1,3,8),(False,True)):
            rows=list(reversed(ROWS)) if reverse else ROWS
            file=Path(d)/"synthetic.parquet"
            pq.write_table(pa.Table.from_pylist(rows,schema=schema),file,row_group_size=size)
            for name,preds in predicates:
                target=expected(rows,preds)
                expressions=[]
                for field,op,w in preds:
                    e=pc.field(field)
                    expressions.append({"==":lambda:e==w,"!=":lambda:e!=w,">":lambda:e>w,
                                        "in":lambda:e.isin(w)}[op]())
                expr=expressions[0]
                for other in expressions[1:]:expr=expr & other
                for route,filters in (("flat",preds),("nested",[preds]),("expression",expr)):
                    info=summary[route];info["calls"]+=1
                    try:observed=pq.read_table(file,filters=filters,columns=["rid"])["rid"].to_pylist()
                    except (ValueError,TypeError,pa.ArrowInvalid,pa.ArrowNotImplementedError) as err:
                        code="error";observed=None;info["errors"]+=1
                        error=type(err).__name__
                    else:
                        code="match" if observed==target else "different";info["matches" if code=="match" else code]+=1
                        error=None
                    details.append(dict(row_group_size=size,reverse=reverse,case=name,route=route,expected=target,
                                        observed=observed,status=code,error=error))
    return {"pyarrow":pa.__version__,"summary":summary,"rows":details}


if __name__=="__main__":
    print(json.dumps(replay(),sort_keys=True,indent=2))
