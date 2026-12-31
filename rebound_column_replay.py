"""Synthetic unique-key Polars handoff: drop one status, bind another."""
import itertools,json
import polars as pl
from rebound_column_receipt import expected,review

def frame(rows,field):
    return pl.LazyFrame(rows,schema={"id":pl.Int64,field:pl.Int64})

def replay(plan,alias,disable):
    o=frame(plan["orders"],"status");s=frame(plan["shipments"],"status");w=frame(plan["wanted"],"expected")
    n=pl.LazyFrame({"id":plan["notes"]},schema={"id":pl.Int64})
    # Use an explicitly distinct name through the filter in the alternate plan.
    col="shipment_status" if alias else "status"
    if alias:s=s.rename({"status":col})
    q=o.join(n,on="id",how="left").select("id").join(s,on="id",how="left").join(w,on="id").filter(pl.col(col)==pl.col("expected"))
    if alias:q=q.select("id",pl.col(col).alias("status"),"expected")
    return [list(r) for r in q.collect(optimizations=pl.QueryOptFlags(join_order=False) if disable else pl.QueryOptFlags()).rows()]

def run():
    counts={k:dict(calls=0,wrong=0,missing=0,extra=0,equal_count_wrong=0) for k in ("default","no_join_order","distinct_alias")}
    examples=[]
    for old,new,want,notes,present,old2 in itertools.product((0,1,None),(0,1,None),(0,1,None),(False,True),(False,True),(8,9)):
        # Second row is an independent always-matching control.
        plan=dict(orders=[{"id":1,"status":old},{"id":2,"status":old2}],
                  notes=[1,2] if notes else [2],
                  shipments=([{"id":1,"status":new}] if present else [])+[{"id":2,"status":8}],
                  wanted=[{"id":1,"expected":want},{"id":2,"expected":8}])
        for name,alias,disable in (("default",False,False),("no_join_order",False,True),("distinct_alias",True,False)):
            obs=replay(plan,alias,disable);r=review(plan,obs)
            c=counts[name];c["calls"]+=1;c["wrong"]+=not r["matched"]
            c["missing"]+=len(r["missing_rows"]);c["extra"]+=len(r["unexpected_rows"])
            c["equal_count_wrong"]+=not r["matched"] and len(obs)==len(r["expected"])
            if name=="default" and not r["matched"] and len(examples)<4:
                examples.append(dict(plan=plan,observed=sorted(obs,key=repr),expected=expected(plan)))
    return dict(polars=pl.__version__,counts=counts,examples=examples)
if __name__=="__main__":print(json.dumps(run(),sort_keys=True,indent=2))
