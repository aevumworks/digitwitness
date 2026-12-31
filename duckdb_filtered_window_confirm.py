"""Repeat the scoped benchmark with alternating query order and full vector checks."""
import duckdb,hashlib,json,platform,statistics,time

N=100_000
WINDOW=" OVER(ORDER BY i ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW)"
EXPRESSIONS={
    "count_value":"count(1) FILTER(WHERE i%10=0)"+WINDOW,
    "sum_case":"coalesce(sum(CASE WHEN i%10=0 THEN 1 ELSE 0 END)"+WINDOW+",0)::BIGINT",
}
c=duckdb.connect(":memory:")
c.execute("SET threads=1")
queries={k:f"SELECT i,{expr} AS c FROM range({N}) t(i)" for k,expr in EXPRESSIONS.items()}
aggregate={k:f"SELECT sum(c),min(c),max(c) FROM ({sql})" for k,sql in queries.items()}
expected=(500050000,1,10000)
# Warm both expressions and check the projected aggregates.
for query in aggregate.values():
    assert c.execute(query).fetchone()==expected
times={k:[] for k in queries}
order=[list(queries),list(reversed(queries)),list(queries)]
for block in order:
    for k in block:
        start=time.perf_counter()
        result=c.execute(aggregate[k]).fetchone()
        times[k].append(time.perf_counter()-start)
        assert result==expected
# Independent full row validation separate from aggregate performance timing.
expected_rows=[(i,i//10+1) for i in range(N)]
digests={}
for key,sql in queries.items():
    actual=c.execute(sql+" ORDER BY i").fetchall()
    assert actual==expected_rows
    digests[key]=hashlib.sha256(json.dumps(actual,separators=(",",":")).encode()).hexdigest()
print(json.dumps({"duckdb":duckdb.__version__,"python":platform.python_version(),
                  "machine":platform.machine(),"platform":platform.system(),"threads":1,"rows":N,
                  "warmup":"one query per expression","timing_order":order,"raw_seconds":times,
                  "median_seconds":{k:statistics.median(v) for k,v in times.items()},
                  "full_vector_sha256":digests,"aggregates":list(expected)},sort_keys=True))
