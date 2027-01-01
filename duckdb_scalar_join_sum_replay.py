"""Ordinary in-memory synthetic scalar aggregate results; no server or customer data."""
import json
import duckdb
from scalar_join_sum_receipt import review

DATA=[('cross128',[70,71]),('exact127',[63,64]),('cross256',[123,134]),
      ('negative',[-70,-71]),('join_multiplicity',[0,0,70,71]),('nulls',[None,70,71]),
      ('allnull',[None,None]),('empty',[])]
results=[]
for label,values in DATA:
 for bound in (-1000,0,70,1000):
  expected_values=[x for x in values if x is not None and x>bound]
  expected=sum(expected_values)*max(1,values.count(0)) if expected_values else None
  for prepared in (False,True):
   for order in (False,True):
    c=duckdb.connect(database=':memory:')
    c.execute('CREATE TABLE t(i INTEGER)')
    if values:c.executemany('INSERT INTO t VALUES (?)',[(v,) for v in values])
    sql='SELECT SUM(a.i) FROM t a LEFT JOIN t b ON b.i=0 WHERE a.i > $1'+(' ORDER BY 1' if order else '')
    try:
     if prepared:
      c.execute('PREPARE s AS '+sql)
      got=c.execute(f'EXECUTE s({bound})').fetchone()[0]
     else:got=c.execute(sql,[bound]).fetchone()[0]
     status='match' if got==expected else 'differs'
     error=None
    except duckdb.Error as e:
     got=None;status='error';error=type(e).__name__
    finally:c.close()
    plan={"left":values,"right":values,"filter_gt":bound,"right_equals":0}
    checked=review(plan,{"status":"error"} if status=="error" else {"status":"ok","sum":got})
    assert checked["expected_sum"]==expected and checked["status"]==status
    results.append(dict(label=label,bound=bound,expected=expected,prepared=prepared,order=order,got=got,status=status,error=error))
print(json.dumps({'version':duckdb.__version__,'cases':results},sort_keys=True,indent=2))
