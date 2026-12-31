"""Native public streamplot artists on synthetic vector fields, Agg backend."""
import json
from itertools import product
from streamplot_norm_receipt import review
def replay():
    import matplotlib
    matplotlib.use("Agg")
    from matplotlib import pyplot as plt, colors
    import numpy as np
    x=np.arange(10,dtype=float);X,Y=np.meshgrid(x,x)
    samples=[("gradient",X+Y+1,1,.4),("ramp",1+3*X+2*Y,.7,1),("reverse",30-2*X-Y,-1,.6)]
    cases=[];summary={}
    for (name,field,u,v),(mode,cls) in product(samples,(("linear",colors.Normalize),("log",colors.LogNorm))):
        source=field.ravel().tolist()
        low,high=min(source),max(source)
        control=None
        for route in ("explicit","unscaled","low-only","high-only","prescaled"):
            kwargs=({"vmin":low,"vmax":high} if route=="explicit" else {"vmin":low} if route=="low-only" else {"vmax":high} if route=="high-only" else {})
            n=cls(**kwargs)
            if route=="prescaled":n.autoscale_None(field)
            fig,ax=plt.subplots(figsize=(3,3),dpi=70)
            try:
                sp=ax.streamplot(x,x,np.full_like(X,u),np.full_like(Y,v),color=field,cmap="viridis",norm=n,density=.7)
                pre=(float(n.vmin),float(n.vmax))
                fig.canvas.draw()
                post=(float(n.vmin),float(n.vmax))
                colors_at_arrows=[tuple(float(round(z,6)) for z in a.get_facecolor()) for a in ax.patches]
                if route=="explicit":control=colors_at_arrows
                expected=review(source,pre,mode=mode,**kwargs)
                after=review(source,post,mode=mode,**kwargs)
                cases.append({"sample":name,"mode":mode,"route":route,"range_correct":expected["accepted"],"after_draw_correct":after["accepted"],
                              "collapsed":expected["collapsed"],"arrow_count":len(colors_at_arrows),"unique_arrow_colors":len(set(colors_at_arrows)),
                              "arrow_colors_match_explicit":colors_at_arrows==control,
                              "bounds":[round(z,6) for z in pre],"expected_bounds":expected["expected"]})
            finally:plt.close(fig)
    for route in ("explicit","unscaled","low-only","high-only","prescaled"):
        a=[r for r in cases if r["route"]==route]
        summary[route]={"cases":len(a),"range_wrong":sum(not r["range_correct"] for r in a),"collapsed":sum(r["collapsed"] for r in a),
                        "arrow_mismatch":sum(not r["arrow_colors_match_explicit"] for r in a)}
    return {"matplotlib":matplotlib.__version__,"summary":summary,"cases":cases}
if __name__=="__main__":print(json.dumps(replay(),sort_keys=True))
