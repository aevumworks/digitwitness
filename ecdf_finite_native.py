"""Native Plotly Express ECDF trace acceptance on invented numeric data."""
import json,sys,math
import plotly
import plotly.express as px
from ecdf_finite_receipt import review

def values(v):
    return [None if x is None or not math.isfinite(float(x)) else float(x) for x in v]

def replay(example=False):
    rows=[]; first=None
    for name,base in [("four",[4,1,3,2]),("ties",[2,2,1,3,1]),("signed",[-3,5,0,-1]),("fractional",[1.25,-0.5,2.75,1.25])]:
      for missing in ("none","interspersed","trailing"):
        raw=base if missing=="none" else [base[0],None,*base[1:],float("nan")] if missing=="interspersed" else [*base,None,None]
        source=values(raw)
        for norm in ("probability","percent","count"):
          for orient in ("v","h"):
            arg={"x":raw} if orient=="v" else {"y":raw}
            fig=px.ecdf(**arg,ecdfnorm=None if norm=="count" else norm,orientation=orient)
            t=fig.data[0];d={"source":source,"trace_x":values(t.x if orient=="v" else t.y),"trace_y":values(t.y if orient=="v" else t.x),"norm":norm}
            r=review(**d)
            control=None
            if missing!="none":
                cleaned=[v for v in source if v is not None]
                cleanarg={"x":cleaned} if orient=="v" else {"y":cleaned}
                ct=px.ecdf(**cleanarg,ecdfnorm=None if norm=="count" else norm,orientation=orient).data[0]
                control=review(source,values(ct.x if orient=="v" else ct.y),values(ct.y if orient=="v" else ct.x),norm)["matches"]
            rows.append({"fixture":name,"missing":missing,"norm":norm,"orientation":orient,**r,"prefilter_matches":control})
            if first is None and not r["finite_levels_match"]:first=d
    return first if example else {"plotly":plotly.__version__,"rows":rows}
if __name__=="__main__":print(json.dumps(replay("--example" in sys.argv),indent=2))
