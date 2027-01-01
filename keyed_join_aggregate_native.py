"""Actual SQLite and optional DuckDB grouped output, invented data only."""
import argparse,json,random,sqlite3
from keyed_join_aggregate_receipt import review

def run(engine):
    if engine=="sqlite":
        connect=lambda:sqlite3.connect(":memory:")
        version=sqlite3.sqlite_version
    else:
        import duckdb
        connect=lambda:duckdb.connect(":memory:")
        version=duckdb.__version__
    r=random.Random(1455)
    keys=[None,"A","B","中文","", "é","e\u0301","a"]
    plans=[{"left":[["A",4],["B",9],[None,None],[None,8]],"right":["A","B",None,None]}]
    for _ in range(39):
        plans.append({"left":[[r.choice(keys),r.choice([None,-9,0,7,200])] for _ in range(r.randrange(15))],
                      "right":[r.choice(keys) for _ in range(r.randrange(15))]})
    cases=[]
    for i,plan in enumerate(plans):
        c=connect()
        try:
            c.execute("CREATE TABLE a(k VARCHAR,amount INTEGER)")
            c.execute("CREATE TABLE b(k VARCHAR)")
            if plan["left"]:c.executemany("INSERT INTO a VALUES (?,?)",plan["left"])
            if plan["right"]:c.executemany("INSERT INTO b VALUES (?)",[(k,) for k in plan["right"]])
            sql="SELECT a.k, COUNT(*), COUNT(a.amount), SUM(a.amount) FROM a LEFT JOIN b ON a.k=b.k GROUP BY a.k"
            got=sorted((list(row) for row in c.execute(sql).fetchall()),key=lambda row:(row[0] is not None,row[0] or ""))
            receipt=review(plan,got)
            assert receipt["matched"],(i,receipt)
            cases.append({"id":i,"plan":plan,"actual":got,"matched":True})
            if i==0:
                wrong_sql="WITH totals AS ("+sql+") SELECT CASE WHEN k='A' THEN 'B' WHEN k='B' THEN 'A' ELSE k END, c, n, s FROM totals"
                # Give the CTE explicit names, portable across native engines.
                wrong_sql=wrong_sql.replace("totals AS (","totals(k,c,n,s) AS (")
                wrong=sorted((list(row) for row in c.execute(wrong_sql).fetchall()),key=lambda row:(row[0] is not None,row[0] or ""))
                assert sum(row[1] for row in wrong)==sum(row[1] for row in got)
                assert sum(row[3] for row in wrong if row[3] is not None)==sum(row[3] for row in got if row[3] is not None)
                bad=review(plan,wrong);assert not bad["matched"] and len(bad["differences"])==2
                cases.append({"id":"wrong-caller-control","plan":plan,"actual":wrong,"matched":False})
        finally:c.close()
    return {"engine":engine,"version":version,"cases":cases}
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--engine",choices=["sqlite","duckdb"],required=True)
    print(json.dumps(run(p.parse_args().engine),ensure_ascii=True,sort_keys=True,indent=2))
