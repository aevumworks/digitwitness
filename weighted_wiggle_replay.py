from fractions import Fraction
from collections import defaultdict
from itertools import product
import json,random
import numpy as np
import matplotlib
matplotlib.use("Agg")
from matplotlib import pyplot as plt
from weighted_wiggle_receipt import expected,review

def oracle(rows):
    layers=len(rows);cols=len(rows[0]);base=[];center=Fraction(0)
    for j in range(cols):
        total=sum(row[j] for row in rows)
        if j:
            # Weighted contribution of each layer's change according to its
            # vertical midpoint relative to the column center.
            for i in range(layers):
                above=sum(rows[k][j] for k in range(i+1,layers))
                relative=(Fraction(2*above+rows[i][j],2*total) if total else Fraction(0))-Fraction(1,2)
                center+=relative*(rows[i][j]-rows[i][j-1])
        base.append(center-Fraction(total,2))
    return [[(base[j]+sum(rows[k][j] for k in range(i)),
              base[j]+sum(rows[k][j] for k in range(i+1))) for j in range(cols)] for i in range(layers)]

def actual_bounds(collections,cols):
    out=[]
    for c in collections:
        vertices=np.concatenate([p.vertices for p in c.get_paths()])
        bands=[]
        for j in range(cols):
            ys=[float(y) for x,y in vertices if x==j]
            if not ys: raise ValueError("missing column")
            bands.append((min(ys),max(ys)))
        out.append(bands)
    return out

def compare(want,actual):
    return sum(abs(float(a)-b)>1e-9 for row,got in zip(want,actual) for pair,vals in zip(row,got) for a,b in zip(pair,vals))

def run():
    rng=random.Random(724)
    samples=[[[3,0,4,2],[2,1,0,5]],[[0,0,0],[0,0,0]],[[1,0,1],[0,1,0]],[[4,4,4],[2,2,2]],[[1,3,2,4,2],[2,1,3,2,3],[1,2,1,3,1]]]
    for layers,cols in product((2,3,5),(3,6)):
        for _ in range(4):samples.append([[rng.randrange(0,7) for j in range(cols)] for i in range(layers)])
    result=defaultdict(lambda:dict(charts=0,wrong_charts=0,wrong_boundaries=0,thickness_wrong=0))
    examples=[]
    for case,rows in enumerate(samples):
        want=oracle(rows);cols=len(rows[0]);x=list(range(cols))
        for mode in ("list-int","int32","int64","float64","explicit"):
            fig,ax=plt.subplots()
            if mode=="explicit":
                cs=[ax.fill_between(x,[float(a) for a,b in row],[float(b) for a,b in row]) for row in want]
            else:
                y=rows if mode=="list-int" else np.array(rows,dtype=mode)
                cs=ax.stackplot(x,y,baseline="weighted_wiggle")
            got=actual_bounds(cs,cols);plt.close(fig)
            wrong=compare(want,got)
            plan={"columns":[str(j) for j in range(cols)],"layers":[{"id":str(i),"values":row} for i,row in enumerate(rows)],"absolute_tolerance":"0.000000001"}
            approved,_=expected(plan)
            if any(approved[str(i),str(j)]!=band for i,row in enumerate(want) for j,band in enumerate(row)):
                raise ValueError("independent recurrence mismatch")
            observed=[{"layer":str(i),"column":str(j),"lower_hex":a.hex(),"upper_hex":b.hex()}
                      for i,row in enumerate(got) for j,(a,b) in enumerate(row)]
            if review(plan,observed)["matched"]!=(wrong==0):raise ValueError("receipt verdict mismatch")
            c=result[mode];c["charts"]+=1;c["wrong_charts"]+=bool(wrong);c["wrong_boundaries"]+=wrong
            c["thickness_wrong"]+=sum(abs((b-a)-rows[i][j])>1e-9 for i,row in enumerate(got) for j,(a,b) in enumerate(row))
            if wrong and mode=="int64" and len(examples)<3:
                examples.append({"case":case,"rows":rows,
                                 "expected":[[[str(a),str(b)] for a,b in row] for row in want],
                                 "actual":[[[a.hex(),b.hex()] for a,b in row] for row in got]})
    return {"matplotlib":matplotlib.__version__,"counts":dict(result),"examples":examples}
if __name__=="__main__":print(json.dumps(run(),indent=2,sort_keys=True))
