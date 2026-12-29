"""Actual nested interval membership vs explicit equality-based rewrite."""
import itertools,json
import duckdb
from interval_membership_receipt import expected,DAY_US
VALUES={
 "48 hours":[0,0,2*DAY_US],"2 days":[0,2,0],"1 month":[1,0,0],"30 days":[0,30,0],
 "-48 hours":[0,0,-2*DAY_US],"-2 days":[0,-2,0],"90 minutes":[0,0,5400000000],
 "1 hour 30 minutes":[0,0,5400000000],"3 days":[0,3,0]}
KINDS={"interval":"{}","union":"union_value(k := {})","map":"map(['k'],[{}])","struct":"struct_pack(k := {})","list":"[{}]"}
PAIRS=[(["48 hours"],["2 days"]),(["1 month"],["30 days"]),(["-48 hours"],["-2 days"]),
       (["90 minutes"],["1 hour 30 minutes"]),(["48 hours"],["3 days"]),
       (["48 hours","1 month"],["2 days","30 days"]),(["48 hours","1 month"],["2 days","3 days"]),
       (["48 hours"],["2 days","2 days"])]
def replay():
    groups={};examples=[]
    with duckdb.connect(":memory:",config={"threads":1}) as c:
        for kind,(left,right) in itertools.product(KINDS,PAIRS):
            wrap=KINDS[kind]
            def sql_list(names):return "["+",".join(wrap.format("INTERVAL '"+x+"'") for x in names)+"]"
            def elements(names):return [{"interval":VALUES[x],"key":"k" if kind in ("union","map","struct") else None} for x in names]
            p={"kind":kind,"left":elements(left),"right":elements(right)};truth=expected(p)
            cte=f"with t as (select {sql_list(left)} as a,{sql_list(right)} as b)"
            native=c.execute(cte+" select list_has_any(a,b),list_has_all(a,b) from t").fetchone()
            # Use direct comparison instead of hash-based membership functions.
            rewrite=c.execute(cte+" select exists(select 1 from unnest(a) ax(x),unnest(b) bys(y) where x=y),not exists(select 1 from unnest(b) bys(y) where not exists(select 1 from unnest(a) ax(x) where x=y)) from t").fetchone()
            for mode,result in (("native",native),("direct_equality",rewrite)):
                obs=dict(zip(("has_any","has_all"),result))
                g=groups.setdefault(kind+"/"+mode,{"checked":0,"different":0,"wrong_fields":0})
                g["checked"]+=1;g["different"]+=obs!=truth;g["wrong_fields"]+=sum(obs[x]!=truth[x] for x in truth)
                if obs!=truth and len(examples)<8:examples.append({"plan":p,"mode":mode,"expected":truth,"actual":obs})
    return {"duckdb":duckdb.__version__,"groups":groups,"examples":examples}
if __name__=="__main__":print(json.dumps(replay(),sort_keys=True,indent=2))
