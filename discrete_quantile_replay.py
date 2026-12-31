"""Actual DuckDB discrete quantile calls over bounded synthetic integer values."""
import itertools,json
import duckdb
from discrete_quantile_receipt import expected,review

def run():
    c=duckdb.connect(":memory:",config={"threads":1})
    counts={}
    examples=[];wrong_examples=[]
    families=[[],[None,None],[0],[1],[0,1,None],[1,3,7,9,None],[-3,-2,1,1,5],list(range(10)),[2,2,2],[-1,0,1,2]]
    for values,q,order in itertools.product(families,("0","0.1","0.25","0.5","0.75","0.9","1"),("asc","desc")):
        c.execute("create or replace temporary table t(x BIGINT)")
        if values:c.executemany("insert into t values (?)",[(x,) for x in values])
        plan=dict(values=values,fraction=q,order=order)
        exprs={"disc_ordered":f"quantile_disc({q} ORDER BY x {order})",
               "alias_ordered":f"quantile({q} ORDER BY x {order})",
               "percentile_within":f"percentile_disc({q}) WITHIN GROUP (ORDER BY x {order})"}
        if order=="asc":exprs.update(disc_direct=f"quantile_disc(x,{q})",alias_direct=f"quantile(x,{q})")
        for name,expr in exprs.items():
            r=counts.setdefault(name+"/"+order,dict(calls=0,match=0,binder_error=0,other_error=0,wrong=0))
            r["calls"]+=1
            try:
                value=c.execute("select "+expr+" from t").fetchone()[0]
                obs=dict(status="ok",value=value if value is None or type(value) is int else str(value))
            except duckdb.BinderException:
                obs=dict(status="error",value=None);r["binder_error"]+=1
            except duckdb.Error:
                obs=dict(status="error",value=None);r["other_error"]+=1
            verdict=review(plan,obs)
            r["match"]+=verdict["matched"]
            r["wrong"]+=not verdict["matched"] and obs["status"]=="ok"
            if not verdict["matched"] and obs["status"]=="ok" and len(wrong_examples)<12:
                wrong_examples.append(dict(form=name,plan=plan,observed=obs,expected=expected(plan)))
            if name=="alias_ordered" and not verdict["matched"] and len(examples)<4 and len(values)>1:
                examples.append(dict(plan=plan,observed=obs,expected=expected(plan)))
    c.close()
    return dict(duckdb=duckdb.__version__,counts=counts,examples=examples,wrong_examples=wrong_examples)
if __name__=="__main__":print(json.dumps(run(),sort_keys=True,indent=2))
