"""Actual DuckDB post-delete SQL tri-state comparison over fictional tables."""
import itertools,json
import duckdb
from sql_not_between_receipt import truth,review

PATTERNS=[[(0,0),(None,1),(0,None)],[(3,0),(None,None),(7,-1)],
          [(4,0),(2,1),(3,None)]]
PREDICATES=[("1","b"),("-1","b"),("b","1")]
def replay():
    count={name:0 for name in ("where_count","case_count","or_count","projected_truth")}
    rows=[]
    for pi,pattern in enumerate(PATTERNS):
        for order in itertools.permutations(range(len(pattern))):
            inserted=[pattern[i] for i in order]
            for deleted in (False,True):
                c=duckdb.connect(":memory:")
                try:
                    c.execute("CREATE TABLE t(a INT,b INT)")
                    c.executemany("INSERT INTO t VALUES (?,?)",inserted)
                    if deleted:c.execute("DELETE FROM t WHERE b=0")
                    survivors=[(i,a,b) for i,(a,b) in enumerate(inserted) if not (deleted and b==0)]
                    for lower,upper in PREDICATES:
                        operands=[{"id":str(i),"value":0 if a is not None else None,
                                   "lower":b if lower=="b" else int(lower),
                                   "upper":b if upper=="b" else int(upper)} for i,a,b in survivors]
                        wanted=sum(truth(row["value"],row["lower"],row["upper"]) is True for row in operands)
                        pred=f"(a-a) NOT BETWEEN {lower} AND {upper}"
                        explicit=f"((a-a)<{lower} OR (a-a)>{upper})"
                        observed={
                            "where_count":c.execute(f"SELECT COUNT(*) FROM t WHERE {pred}").fetchone()[0],
                            "case_count":c.execute(f"SELECT SUM(CASE WHEN {pred} THEN 1 ELSE 0 END) FROM t").fetchone()[0],
                            "or_count":c.execute(f"SELECT SUM(CASE WHEN {explicit} THEN 1 ELSE 0 END) FROM t").fetchone()[0]}
                        actual={"true":[],"false":[],"unknown":[]}
                        for rowid,p in c.execute(f"SELECT rowid,({pred}) FROM t ORDER BY rowid").fetchall():
                            actual["true" if p is True else "false" if p is False else "unknown"].append(str(rowid))
                        flags={k:v==wanted for k,v in observed.items()}
                        flags["projected_truth"]=review(operands,actual)["matched"]
                        for k,ok in flags.items():count[k]+=not ok
                        rows.append({"pattern":pi,"order":list(order),"deleted":deleted,"lower":lower,"upper":upper,
                            "expected_true_count":wanted,"observed":observed,"projected_truth_matched":flags["projected_truth"]})
                finally:c.close()
    return {"duckdb":duckdb.__version__,"cases":len(rows),"mismatches":count,"rows":rows}
if __name__=="__main__":print(json.dumps(replay(),sort_keys=True,indent=2))
