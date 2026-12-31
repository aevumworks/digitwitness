"""Native Agg replay of finite bar placement, missing slots, and zero substitution."""
import itertools,json
import matplotlib
matplotlib.use("Agg")
from matplotlib.figure import Figure
from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.colors import to_hex
from polar_bar_receipt import prepare,review

COLORS=["#b83e36","#0b816b","#da921c","#3549ba"]


def capture(plan,values,batched):
    fig=Figure(figsize=(2.6,2.6),dpi=90);canvas=FigureCanvasAgg(fig)
    ax=fig.add_subplot(111,projection="polar")
    ax.set_ylim(0,5)
    ax.set_xticks([v["theta"] for v in plan],[v["id"] for v in plan])
    ax.set_yticks([1,3,5])
    # All slots stay in the approved tick roster.
    groups=[values] if batched else [[v] for v in values]
    obs=[]
    for group in groups:
        if not group:continue
        bars=ax.bar([v["theta"] for v in group],[v["height"] for v in group],
                    width=[v["width"] for v in group],bottom=[v["bottom"] for v in group],
                    color=[v["color"] for v in group],edgecolor="none",linewidth=0,align="center")
        for v,p in zip(group,bars):
            p.set_gid(v["id"])
            obs.append(dict(id=p.get_gid(),theta=float(p.get_x()+p.get_width()/2),
                            width=float(p.get_width()),bottom=float(p.get_y()),height=float(p.get_height()),
                            color=to_hex(p.get_facecolor())))
    canvas.draw()
    return obs,bytes(canvas.buffer_rgba())


def run():
    counts=dict(plans=0,renders=0,batch_receipt_pass=0,manual_pixels_match=0,
                zero_receipt_reject=0,zero_pixels_match=0,compacted_receipt_reject=0,
                compacted_pixels_match=0,all_null=0)
    examples=[]
    for mask,bottom in itertools.product(range(16),(0,0.5)):
        plan=[dict(id=f"B{i}",theta=t,width=0.45,bottom=bottom,
                   height=None if mask&(1<<i) else h,color=COLORS[i])
              for i,(t,h) in enumerate(zip((0.5,1.5,2.5,4.0),(2,0,3,1)))]
        finite=prepare(plan)
        batch,pixels=capture(plan,finite,True)
        manual,manual_pixels=capture(plan,[v for v in plan if v["height"] is not None],False)
        zero=[dict(v,height=0) if v["height"] is None else v for v in plan]
        zero_obs,zero_px=capture(plan,zero,True)
        compact=[dict(v,theta=plan[i]["theta"],color=plan[i]["color"]) for i,v in enumerate(finite)]
        compact_obs,compact_px=capture(plan,compact,True)
        counts["plans"]+=1;counts["renders"]+=4
        counts["batch_receipt_pass"]+=review(plan,batch)["matched"]
        assert review(plan,manual)["matched"]
        counts["manual_pixels_match"]+=pixels==manual_pixels
        counts["zero_receipt_reject"]+=not review(plan,zero_obs)["matched"]
        counts["zero_pixels_match"]+=pixels==zero_px
        counts["compacted_receipt_reject"]+=not review(plan,compact_obs)["matched"]
        counts["compacted_pixels_match"]+=pixels==compact_px
        counts["all_null"]+=not finite
        if mask==2 and bottom==0:
            examples.append(dict(plan=plan,observed=batch,zero=zero_obs,compacted=compact_obs,
                                 zero_pixels_match=pixels==zero_px))
    return dict(matplotlib=matplotlib.__version__,counts=counts,examples=examples)
if __name__=="__main__":print(json.dumps(run(),sort_keys=True,indent=2))
