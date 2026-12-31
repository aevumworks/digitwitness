"""Create a checked static numeric secondary axis on a Matplotlib chart.

Not a dynamically linked SecondaryAxis replacement. The caller approves
numeric anchors and exact parent limits; recheck after any layout or scale change.
"""
from axis_alignment_receipt import review, SCALES


SCALE_KW={"linear":{},"log":{"base":10},"symlog":{"base":10,"linthresh":1,"linscale":1},
          "asinh":{"linear_width":1},"logit":{}}


def plan_for(ax,direction,scale,limits,anchors,tolerance):
    if direction not in ("x","y") or scale not in SCALES:
        raise ValueError("supported direction and scale required")
    if getattr(ax,"get_"+direction+"scale")()!=scale or list(getattr(ax,"get_"+direction+"lim")())!=list(limits):
        raise ValueError("parent scale or limits differ from approval")
    bbox=ax.bbox
    bounds=[float(bbox.x0),float(bbox.x1)] if direction=="x" else [float(bbox.y0),float(bbox.y1)]
    return {"scale":scale,"parent_limits":list(limits),"display_bounds_px":bounds,
            "anchors":anchors,"tolerance_px":tolerance}


def check_parent(ax,direction,plan):
    i=0 if direction=="x" else 1
    observations=[]
    for a in plan["anchors"]:
        p=a["parent_value"]
        # Keep the unused coordinate inside the other axis's valid domain.
        other=ax.get_ylim()[0] if direction=="x" else ax.get_xlim()[0]
        xy=(p,other) if direction=="x" else (other,p)
        observations.append({"secondary_value":a["secondary_value"],"center_px":float(ax.transData.transform(xy)[i])})
    return review(plan,observations)


def check_fixed_axis(ax,twin,direction,scale,limits,anchors,tolerance=.5):
    ax.figure.canvas.draw()
    plan=plan_for(ax,direction,scale,limits,anchors,tolerance)
    parent=check_parent(ax,direction,plan)
    if getattr(twin,"get_"+direction+"scale")()!=scale or list(getattr(twin,"get_"+direction+"lim")())!=list(limits):
        raise ValueError("static secondary scale or limits changed")
    axis=getattr(twin,direction+"axis")
    ticks=axis.get_major_ticks()
    if len(ticks)!=len(anchors):
        raise ValueError("static tick roster changed")
    import numpy as np
    observed=[]
    labels=[]
    for tick,a in zip(ticks,anchors):
        if tick.get_loc()!=a["parent_value"]:
            raise ValueError("static tick value changed")
        lines=[line for line in (tick.tick1line,tick.tick2line) if line.get_visible()]
        if not lines:
            raise ValueError("static tick is not visible")
        line=lines[0]
        pos=line.get_transform().transform(np.column_stack((line.get_xdata(),line.get_ydata())))
        observed.append({"secondary_value":a["secondary_value"],"center_px":float(pos[0,0 if direction=="x" else 1])})
        visible=[label.get_text() for label in (tick.label1,tick.label2) if label.get_visible()]
        labels.append(visible==[str(a["secondary_value"])])
    secondary=review(plan,observed)
    return {"accepted":parent["matched"] and secondary["matched"] and all(labels),
            "parent":parent,"secondary":secondary,"labels_match":all(labels)}


def add_fixed_axis(ax,direction,scale,limits,anchors,tolerance=.5):
    ax.figure.canvas.draw()
    plan=plan_for(ax,direction,scale,limits,anchors,tolerance)
    if not check_parent(ax,direction,plan)["matched"]:
        raise ValueError("parent coordinates differ from approved scale model")
    twin=ax.twiny() if direction=="x" else ax.twinx()
    try:
        getattr(twin,"set_"+direction+"scale")(scale,**SCALE_KW[scale])
        getattr(twin,"set_"+direction+"lim")(*limits)
        getattr(twin,"set_"+direction+"ticks")([a["parent_value"] for a in anchors],
                                               labels=[str(a["secondary_value"]) for a in anchors])
        result=check_fixed_axis(ax,twin,direction,scale,limits,anchors,tolerance)
        if not result["accepted"]:
            raise ValueError("static secondary coordinate or label differs")
        return twin,result
    except Exception:
        twin.remove()
        raise
