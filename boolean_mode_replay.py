from itertools import product
from collections import Counter,defaultdict
import json
import pyarrow as pa,pyarrow.compute as pc
from boolean_mode_receipt import expected as receipt_expected,review

def expected(values,n,skip,min_count):
    valid=[x for x in values if x is not None]
    if (not skip and len(valid)!=len(values)) or len(valid)<min_count:return []
    c=Counter(valid)
    return [{"mode":v,"count":count} for v,count in sorted(c.items(),key=lambda row:(-row[1],row[0]))[:n]]

def run():
    counts=defaultdict(lambda:dict(calls=0,wrong=0,eligibility_wrong=0))
    examples=[]
    for data in product((None,False,True),repeat=4):
        for offset in range(1,len(data)):
            for length in range(1,len(data)-offset+1):
                vals=list(data[offset:offset+length]);non_null=sum(x is not None for x in vals)
                for n,skip,min_count,variant in product((1,2),(True,False),(non_null,non_null+1,non_null+2),("cold-bool-slice","warm-bool-slice","materialized-bool","cold-int-slice")):
                    if variant=="materialized-bool":
                        a=pa.array(vals,type=pa.bool_())
                    elif variant=="cold-int-slice":
                        a=pa.array([int(x) if x is not None else None for x in data],type=pa.int64()).slice(offset,length)
                    else:
                        a=pa.array(data,type=pa.bool_()).slice(offset,length)
                        if variant=="warm-bool-slice":
                            if a.null_count!=len(vals)-non_null:raise ValueError("null count control")
                    want=expected(vals,n,skip,min_count)
                    raw=pc.mode(a,n=n,skip_nulls=skip,min_count=min_count).to_pylist()
                    got=[{"mode":bool(x["mode"]),"count":int(x["count"])} for x in raw]
                    plan={"source":list(data),"offset":offset,"length":length,"n":n,"skip_nulls":skip,"min_count":min_count}
                    if receipt_expected(plan)[0]!=want or review(plan,got)["matched"]!=(got==want):raise ValueError("independent mode receipt mismatch")
                    key=variant+"/"+("skip" if skip else "strict")
                    c=counts[key];c["calls"]+=1;c["wrong"]+=got!=want;c["eligibility_wrong"]+=bool(got)!=bool(want)
                    if got!=want and len(examples)<12:
                        examples.append(dict(source=data,offset=offset,length=length,values=vals,n=n,skip=skip,min_count=min_count,variant=variant,expected=want,actual=got))
    return {"pyarrow":pa.__version__,"counts":dict(counts),"examples":examples}
if __name__=="__main__":print(json.dumps(run(),sort_keys=True,indent=2))
