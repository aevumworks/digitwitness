"""Actual Matplotlib zero-baseline stacks, masked data vs finite controls."""
import json
from itertools import product
from masked_stack_area_receipt import expected,review
def replay():
    import matplotlib
    matplotlib.use("Agg")
    from matplotlib import pyplot as plt
    import numpy as np
    from matplotlib.path import Path
    base=[[1,2,0,4,5,6],[2,1,3,0,2,4],[1,2,1,2,3,1]]
    masks=[[],[(0,2)],[(1,3)],[(2,0),(2,5)],[(0,1),(1,4)],[(0,0),(0,1),(0,3),(1,5)]]
    summary={k:{"plots":0,"wrong":0,"affected_layers":0} for k in ("masked","nan","manual")}
    samples=[]
    for mask,hidden in product(masks,(99,-29)):
        approved=[r.copy() for r in base]
        for i,j in mask:approved[i][j]=None
        x=np.arange(len(base[0]),dtype=float)
        for route in summary:
            fig,ax=plt.subplots(figsize=(3,2),dpi=70)
            try:
                if route=="masked":
                    ys=[np.ma.array([hidden if v is None else v for v in row],mask=[v is None for v in row],dtype=float) for row in approved]
                    artists=ax.stackplot(x,*ys,baseline="zero")
                elif route=="nan":
                    ys=np.array([[np.nan if v is None else v for v in row] for row in approved],dtype=float)
                    artists=ax.stackplot(x,*ys,baseline="zero")
                else:
                    artists=[]
                    for i in range(len(approved)):
                        bottom=[];top=[]
                        for j in range(len(x)):
                            prefix=[approved[k][j] for k in range(i+1)]
                            if None in prefix:bottom.append(np.nan);top.append(np.nan)
                            else:bottom.append(sum(prefix[:-1]));top.append(sum(prefix))
                        artists.append(ax.fill_between(x,bottom,top))
                fig.canvas.draw()
                observed=[]
                for artist in artists:
                    paths=[]
                    for path in artist.get_paths():
                        vertices=[(float(a),float(b)) for index,(a,b) in enumerate(path.vertices) if path.codes is None or path.codes[index]!=Path.CLOSEPOLY]
                        paths.append(vertices)
                    observed.append(paths)
                r=review(approved,observed)
                t=summary[route];t["plots"]+=1;t["wrong"]+=not r["accepted"];t["affected_layers"]+=len(r["affected_layers"])
                if route=="masked" and not r["accepted"] and len(samples)<4:
                    samples.append({"mask":mask,"hidden":hidden,"approved":approved,"observed":observed,"receipt":r})
            finally:plt.close(fig)
    return {"matplotlib":matplotlib.__version__,"summary":summary,"examples":samples}
if __name__=="__main__":print(json.dumps(replay(),sort_keys=True))
