"""Native DuckDB reproduction; compare only complete odd centered frames."""
import json
import duckdb
from timetz_window_receipt import review,METHODS

def label(h,offset,us=0):
    local=h*60+offset
    assert 0<=local<1440
    return f"{local//60:02d}:{local%60:02d}:00.{us:06d}{'+' if offset>=0 else '-'}{abs(offset)//60:02d}:{abs(offset)%60:02d}"

def capture():
    c=duckdb.connect()
    records=[]
    for shape in ((8,9,10,11,12,10,8),(12,8,11,9,10,12,9),(9,9,9,9,9,9,9),(10,11,10,9,10,11,9)):
        for offsets in ((0,)*7,(60,)*7,(300,-180,120,-120,60,0,180),(-300,120,0,300,-60,180,-120)):
            labels=[label(h,o,i if len(set(shape))==1 else 0) for i,(h,o) in enumerate(zip(shape,offsets))]
            for radius in (1,2,3):
                plan={"labels":labels,"radius":radius}
                args=[v for i,s in enumerate(labels) for v in (i,s)]
                sql="WITH v(i,t) AS (VALUES "+",".join(["(?::INTEGER,?::TIMETZ)"]*len(labels))+"), n AS (SELECT i,t, CAST(timezone('UTC',t) AS TIME) AS u FROM v) "
                sql+="SELECT i,median(t) OVER w,quantile_cont(t,0.5) OVER w,quantile_disc(t,0.5) OVER w,median(u) OVER w,quantile_cont(u,0.5) OVER w,quantile_disc(u,0.5) OVER w FROM n WINDOW w AS (ORDER BY i ROWS BETWEEN "+str(radius)+" PRECEDING AND "+str(radius)+" FOLLOWING) QUALIFY i >= "+str(radius)+" AND i < "+str(len(labels)-radius)+" ORDER BY i"
                raw={};normalized={};agg={}
                for i,*values in c.execute(sql,args).fetchall():
                    if radius<=i<len(labels)-radius:
                        raw[str(i)]=dict(zip(METHODS,[v.isoformat() for v in values[:3]]))
                        normalized[str(i)]=dict(zip(METHODS,[v.isoformat()+"Z" for v in values[3:]]))
                        vals=c.execute("SELECT median(t),quantile_cont(t,0.5),quantile_disc(t,0.5) FROM (VALUES "+",".join(["(?::TIMETZ)"]*(2*radius+1))+") v(t)",labels[i-radius:i+radius+1]).fetchone()
                        agg[str(i)]=dict(zip(METHODS,[v.isoformat() for v in vals]))
                rows=[]
                for a,b,d in zip(review(plan,raw)["rows"],review(plan,normalized)["rows"],review(plan,agg)["rows"]):
                    rows.append([a["row"],a["expected_us"],*[q["observed_us"][m] for q in (a,b,d) for m in METHODS]])
                records.append({"plan":plan,"rows":rows})
    c.close()
    return {"duckdb":duckdb.__version__,"columns":["row","expected_us",*[f"{path}_{m}" for path in ("window","normalized","aggregate") for m in METHODS]],"records":records}

if __name__=="__main__":print(json.dumps(capture(),sort_keys=True,separators=(",",":")))
