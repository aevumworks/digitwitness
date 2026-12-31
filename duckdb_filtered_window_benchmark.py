"""Local bounded performance comparison; all SQL input is synthetic."""
import duckdb,time,json,statistics
c=duckdb.connect(":memory:");c.execute("SET threads=1")
out=[]
for n in (25000,50000,100000):
    row={"n":n}
    for label,expr in [("count_value","count(1) FILTER(WHERE i%10=0)"),
                       ("count_star","count(*) FILTER(WHERE i%10=0)"),
                       ("sum_case","coalesce(sum(CASE WHEN i%10=0 THEN 1 ELSE 0 END) OVER(ORDER BY i ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW),0)::BIGINT")]:
        if label!="sum_case": expr+=" OVER(ORDER BY i ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW)"
        sql=f"SELECT sum(c),min(c),max(c) FROM (SELECT {expr} AS c FROM range({n}) t(i))"
        timings=[]
        for _ in range(3):
            start=time.perf_counter();result=c.execute(sql).fetchone();timings.append(time.perf_counter()-start)
        expected=(10*(n//10)*(n//10+1)//2,1,n//10)
        assert result==expected,(label,n,result,expected)
        row[label]={"median_seconds":statistics.median(timings),"aggregates":list(result)}
    out.append(row)
print(json.dumps({"duckdb":duckdb.__version__,"threads":1,"cases":out},sort_keys=True))
