"""Native filtered default RANGE and explicit peers; local synthetic SQL only."""
import hashlib,json
from filtered_range_count import prefix_counts


def replay():
    import duckdb
    con=duckdb.connect(":memory:");con.execute("SET threads=1")
    con.execute("CREATE TABLE sample(id INT,p INT,k INT,v INT,flag BOOLEAN)")
    rows=[]
    for i in range(60):
        rows.append((i,i%3,None if i%7==0 else (i//3)%5,None if i%4==0 else i-20,None if i%9==0 else i%5<3))
    rows.reverse()
    con.executemany("INSERT INTO sample VALUES (?,?,?,?,?)",rows)
    cases=[]
    for desc in (False,True):
        for nf in (False,True):
            order="ORDER BY k "+("DESC" if desc else "ASC")+(" NULLS FIRST" if nf else " NULLS LAST")
            ref=sorted(prefix_counts(rows,descending=desc,nulls_first=nf))
            exprs=["count(v) FILTER(WHERE flag)","count(*) FILTER(WHERE flag AND v IS NOT NULL)",
                   "sum(CASE WHEN flag AND v IS NOT NULL THEN 1 ELSE 0 END)"]
            fields=[]
            for frame in (""," RANGE BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW"):
                for j,expr in enumerate(exprs):
                    field=expr+f" OVER(PARTITION BY p {order}{frame})"
                    if j==2:field="coalesce("+field+",0)::BIGINT"
                    fields.append(field)
            sql="SELECT id,"+",".join(fields)+f",count(v) FILTER(WHERE flag) OVER(PARTITION BY p {order}, id ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW) FROM sample ORDER BY id"
            result=con.execute(sql).fetchall()
            expected=[(i,)+(v,)*6 for i,v in ref]
            correct=[r[:-1] for r in result]
            if correct!=expected:
                raise AssertionError("native range/default differs from exact peer reference")
            cases.append({"descending":desc,"nulls_first":nf,"rows":len(result),
                          "different_from_rows_frame":sum(r[1]!=r[-1] for r in result),
                          "sha256":hashlib.sha256(json.dumps(correct,separators=(",",":")).encode()).hexdigest()})
    con.close()
    return {"duckdb":duckdb.__version__,"cases":cases}


if __name__=="__main__":
    print(json.dumps(replay(),sort_keys=True))
