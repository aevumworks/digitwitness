"""Pure synthetic histogram fixture; no plotting dependencies."""
BINS=[0,1,2,3,4]
GROUPS=[[0.25,0.75,1.25,3.25,4],[0.5,2.25,2.75,2.75],[1.5,1.5,2.5,3.5]]
WEIGHTS=[[0.5,1.5,2,3,1],[1,2,0.5,1.5],[2,1,1.5,0.5]]
BASES={"none":None,"zero":0.0,"positive":2.5,"negative":-2.0,"per_bin":[0.0,1.5,-2.0,3.0]}
def expected(weighted,bottom):
    totals=[0.0]*4;result=[]
    weights=WEIGHTS if weighted else [[1.0]*len(g) for g in GROUPS]
    for group,w in zip(GROUPS,weights):
        counts=[0.0]*4
        for x,v in zip(group,w):
            ix=min(int(x),3);counts[ix]+=v
        layers=[]
        for i,n in enumerate(counts):
            layers.append([bottom[i]+totals[i],n]);totals[i]+=n
        result.append(layers)
    return result

def contract(weighted,label):
    bottom=BASES[label]
    base=[0.0]*4 if bottom is None else [bottom]*4 if isinstance(bottom,float) else list(bottom)
    wanted=expected(weighted,base)
    return {"bins":[{"id":str(i),"baseline":str(v)} for i,v in enumerate(base)],
            "layers":[{"id":str(k),"counts":[{"bin":str(i),"count":str(v[1])} for i,v in enumerate(layer)]} for k,layer in enumerate(wanted)],
            "absolute_tolerance":"0"}

def observations(actual):
    return [{"layer":str(k),"bin":str(i),"origin":str(v[0]),"extent":str(v[1])} for k,layer in enumerate(actual) for i,v in enumerate(layer)]
