"""Native Agg tick-center replay over controlled axis fixtures."""
import json,math,os,tempfile
from pathlib import Path
from axis_alignment_receipt import review
from fixed_secondary_axis import add_fixed_axis,check_fixed_axis
CACHE=tempfile.TemporaryDirectory()
os.environ["MPLCONFIGDIR"]=CACHE.name
os.environ["XDG_CACHE_HOME"]=CACHE.name
import matplotlib
matplotlib.use("Agg")
from matplotlib.figure import Figure
from matplotlib.backends.backend_agg import FigureCanvasAgg
import numpy as np

FIXTURES={
 "linear":({},(-3.,100.),(-2.,0.,1.,10.,50.)),
 "log":({},(.1,100.),(.2,1.,3.,10.,50.)),
 "symlog":({"linthresh":1.},(-100.,100.),(-50.,-1.,0.,1.,10.,50.)),
 "asinh":({"linear_width":1.},(-100.,100.),(-50.,-1.,0.,1.,10.,50.)),
 "logit":({},(.05,.95),(.1,.2,.5,.8,.9)),
}
def tick_coordinate(axis,expected,direction):
    ticks=axis.get_major_ticks()
    assert len(ticks)==len(expected)
    result=[]
    for tick,label in zip(ticks,expected):
        assert np.isclose(tick.get_loc(),label,rtol=0,atol=1e-9)
        visible=[line for line in (tick.tick1line,tick.tick2line) if line.get_visible()]
        assert visible,(direction,label)
        line=visible[0]
        pos=line.get_transform().transform(np.column_stack((line.get_xdata(),line.get_ydata())))
        result.append(float(pos[0,0 if direction=="x" else 1]))
    return result
def trial(scale,direction,inverted,shift,dpi):
    kw,lim,points=FIXTURES[scale]
    if inverted:lim=lim[::-1]
    transform=lambda x:2*x+shift
    inverse=lambda x:(x-shift)/2
    f=Figure(figsize=(6,4),dpi=dpi)
    FigureCanvasAgg(f)
    a=f.add_subplot()
    getattr(a,"set_"+direction+"scale")(scale,**kw)
    getattr(a,"set_"+direction+"lim")(*lim)
    sec=(a.secondary_xaxis("top",functions=(transform,inverse)) if direction=="x" else a.secondary_yaxis("right",functions=(transform,inverse)))
    mapped=[transform(p) for p in points]
    getattr(sec,"set_"+direction+"ticks")(mapped)
    f.canvas.draw()
    sec_axis=getattr(sec,direction+"axis")
    bbox=a.bbox; base=float(bbox.x0 if direction=="x" else bbox.y0); extent=float(bbox.width if direction=="x" else bbox.height)
    parent_actual=[float(a.transData.transform((p,0) if direction=="x" else (0,p))[0 if direction=="x" else 1]) for p in points]
    observed=tick_coordinate(sec_axis,mapped,direction)
    anchors=[{"parent_value":p,"secondary_value":m} for p,m in zip(points,mapped)]
    twin,verified=add_fixed_axis(a,direction,scale,lim,anchors)
    assert verified["accepted"] and verified["labels_match"]
    control=tick_coordinate(getattr(twin,direction+"axis"),points,direction)
    plan={"scale":scale,"parent_limits":list(lim),"display_bounds_px":[base,base+extent],
          "anchors":anchors,"tolerance_px":0.5}
    def check(values):return review(plan,[{"secondary_value":m,"center_px":x} for m,x in zip(mapped,values)])
    checks=[check(parent_actual),check(observed),check(control)]
    assert checks[0]["matched"] and checks[2]["matched"], (scale,direction,checks)
    return {"points":len(points),"parent_matches":checks[0]["matched"],"native_matches":checks[1]["matched"],
            "manual_display_matches":checks[2]["matched"],"native_ticks_over_half_pixel":checks[1]["misaligned"],
            "native_max_error_px":round(checks[1]["max_error_px"],6)}
def helper_controls():
    f=Figure(figsize=(4,3),dpi=80);FigureCanvasAgg(f)
    a=f.add_subplot();a.set_xscale("symlog",linthresh=1);a.set_xlim(-100,100)
    anchors=[{"parent_value":p,"secondary_value":2*p} for p in (-50,-1,0,1,10,50)]
    twin,result=add_fixed_axis(a,"x","symlog",[-100,100],anchors)
    assert result["accepted"]
    twin.set_xticks([v["parent_value"] for v in anchors],labels=["wrong"]*len(anchors))
    assert not check_fixed_axis(a,twin,"x","symlog",[-100,100],anchors)["accepted"]
    a.set_xlim(-50,50)
    try:check_fixed_axis(a,twin,"x","symlog",[-100,100],anchors)
    except ValueError:pass
    else:raise AssertionError("changed parent limits accepted")
    n=len(f.axes)
    try:add_fixed_axis(a,"x","symlog",[-100,100],anchors)
    except ValueError:pass
    else:raise AssertionError("unapproved parent accepted")
    assert len(f.axes)==n


def main():
    helper_controls()
    rows={}
    for scale in FIXTURES:
      for direction in ("x","y"):
       for inverted in (False,True):
        for shift in (0.,7.):
         for dpi in (80,160):
          key=f"{scale}:{direction}:{inverted}:{shift}:{dpi}"
          rows[key]=trial(scale,direction,inverted,shift,dpi)
    print(json.dumps({"matplotlib":matplotlib.__version__,"numpy":np.__version__,"cases":rows},sort_keys=True,indent=2))
if __name__=="__main__":main()
