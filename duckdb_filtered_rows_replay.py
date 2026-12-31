"""Native local DuckDB filtered count comparison, all inputs invented."""
import hashlib
import json
from filtered_rows_count import counts

FRAMES=[(None,0,"UNBOUNDED PRECEDING AND CURRENT ROW"),
        (-2,-1,"2 PRECEDING AND 1 PRECEDING"),(1,2,"1 FOLLOWING AND 2 FOLLOWING"),
        (-1,1,"1 PRECEDING AND 1 FOLLOWING"),(None,None,"UNBOUNDED PRECEDING AND UNBOUNDED FOLLOWING"),
        (0,0,"CURRENT ROW AND CURRENT ROW")]


def replay():
    import duckdb
    con=duckdb.connect(":memory:");con.execute("SET threads=1")
    con.execute("CREATE TABLE samples(id INT,p INT,k INT,v INT,flag BOOLEAN)")
    rows=[]
    for i in range(60):
        rows.append((i,i%4,(i//4)%5,None if i%3==0 or i%4==0 else i-30,None if i%7==0 else i%5<3))
    rows.reverse()
    con.executemany("INSERT INTO samples VALUES (?,?,?,?,?)",rows)
    reports=[]
    for lower,upper,frame in FRAMES:
        ref=sorted(counts(rows,lower,upper))
        window=f"OVER(PARTITION BY p ORDER BY k,id ROWS BETWEEN {frame})"
        sql=f"""SELECT id, count(v) FILTER(WHERE flag) {window},
             count(*) FILTER(WHERE flag AND v IS NOT NULL) {window},
             coalesce(sum(CASE WHEN flag AND v IS NOT NULL THEN 1 ELSE 0 END) {window},0)::BIGINT
             FROM samples ORDER BY id"""
        native=con.execute(sql).fetchall()
        expected=[(i,v,v,v) for i,v in ref]
        if native!=expected:
            raise AssertionError("native output differs from independent ordered frame receipt")
        reports.append({"frame":frame,"rows":len(native),"zero_count":sum(x[1]==0 for x in native),
                        "sha256":hashlib.sha256(json.dumps(native,separators=(",",":")).encode()).hexdigest()})
    con.close()
    return {"duckdb":duckdb.__version__,"cases":reports}


if __name__=="__main__":
    print(json.dumps(replay(),sort_keys=True))
