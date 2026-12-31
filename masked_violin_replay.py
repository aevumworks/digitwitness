"""Observe actual violin artists on invented masked and compressed inputs."""
import itertools
import json
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from masked_violin_receipt import FIELDS,review


def capture(data):
    fig,ax=plt.subplots(figsize=(2,2),dpi=50)
    try:
        parts=ax.violinplot(data,showmeans=True,showmedians=True,points=32)
        fig.canvas.draw()
        result=[]
        for i,body in enumerate(parts["bodies"]):
            paths=[p.vertices for p in body.get_paths() if len(p.vertices)]
            vertices=np.concatenate(paths) if paths else np.empty((0,2))
            y=vertices[:,1]
            body_min=float(y.min()) if len(y) and np.isfinite(y).all() else None
            body_max=float(y.max()) if len(y) and np.isfinite(y).all() else None
            def ordinate(k):
                segment=parts[k].get_segments()[i]
                if len(segment)!=2 or not np.isfinite(segment).all():return None
                assert segment[0,1]==segment[1,1]
                return float(segment[0,1])
            result.append(dict(zip(FIELDS,[ordinate("cmins"),ordinate("cmaxes"),ordinate("cmeans"),ordinate("cmedians"),
                                            body_min,body_max])))
        return result
    finally:plt.close(fig)


def experiment():
    base=[[2,4,6,8,10,12],[3,7,11,15,19,23]]
    masks=[[],[0],[5],[1,3]]
    cases=[]
    for layout,mask,hidden,route in itertools.product(("one","matrix","list"),masks,(-99,101),("masked","compressed")):
        rows=[list(r) for r in base[:1 if layout=="one" else 2]]
        logical=[[None if i in mask else x for i,x in enumerate(r)] for r in rows]
        arrays=[np.ma.array([hidden if i in mask else x for i,x in enumerate(r)],mask=[i in mask for i in range(len(r))]) for r in rows]
        if route=="compressed":
            data=[[x for x in r if x is not None] for r in logical]
        elif layout=="one":data=arrays[0]
        elif layout=="matrix":data=np.ma.column_stack(arrays)
        else:data=arrays
        result=capture(data);receipt=review(logical,result)
        if route=="compressed" and not receipt["accepted"]:raise RuntimeError("compressed control differs")
        cases.append({"layout":layout,"mask":mask,"hidden":hidden,"route":route,"source":logical,"observed":result,"receipt":receipt})
    return {"matplotlib":matplotlib.__version__,"numpy":np.__version__,"cases":cases}


if __name__=="__main__":print(json.dumps(experiment(),sort_keys=True,separators=(",",":")))
