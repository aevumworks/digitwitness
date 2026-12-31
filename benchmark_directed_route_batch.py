"""Synthetic performance comparison; equality is mandatory, timing is descriptive."""
import json,random,statistics,time
from directed_route_receipt import review,review_many

def benchmark():
    r=random.Random(41);n=40
    g=[[0 if a==b else 1+r.randrange(5) for b in range(n)] for a in range(n)]
    q=[];d=[]
    for i in range(128):
        a=r.randrange(n);b=(a+1+r.randrange(n-1))%n
        q.append({"id":str(i),"source":a,"target":b})
        d.append({"id":str(i),"path":[a,b],"cost":g[a][b]})
    p={"graph":g,"queries":q}
    def repeated():return [{"id":x["id"],**review(g,x["source"],x["target"],y["path"],y["cost"])} for x,y in zip(q,d)]
    def batch():return review_many(p,d)["rows"]
    measured=[[],[]]
    for trial in range(3):
        outputs={}
        for i in (0,1) if trial%2==0 else (1,0):
            start=time.perf_counter()
            outputs[i]=(repeated,batch)[i]()
            measured[i].append(time.perf_counter()-start)
        assert outputs[0]==outputs[1]
    a,b=map(statistics.median,measured)
    return {"vertices":n,"queries":len(q),"trials":3,"all_reports_equal":True,
            "repeated_seconds":a,"batch_seconds":b,"ratio":a/b}

if __name__=="__main__":print(json.dumps(benchmark(),sort_keys=True))
