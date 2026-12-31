"""Independent center-relative radial label placement for ordinary pies."""
import math

def expected(weights,center,radius,distance,start,ccw,rotate):
    if not weights or any(type(w) is not int or w<=0 for w in weights):raise ValueError("positive integer weights")
    if len(center)!=2 or any(type(v) not in (int,float) or not math.isfinite(v) for v in (*center,radius,distance,start)) or radius<=0 or distance<=0:
        raise ValueError("finite positive radius/distance")
    if type(ccw) is not bool or type(rotate) is not bool:raise ValueError("explicit direction and rotation policy")
    total=sum(weights);prior=0;result=[]
    for w in weights:
        angle=start+(1 if ccw else -1)*360*(prior+w/2)/total
        prior+=w
        dx,dy=math.cos(math.radians(angle)),math.sin(math.radians(angle))
        if abs(dx)<1e-9 or abs(dy)<1e-9:raise ValueError("cardinal-boundary label outside scope")
        result.append({"position":[center[0]+radius*distance*dx,center[1]+radius*distance*dy],
                       "ha":"left" if dx>0 else "right",
                       "va":("bottom" if dy>0 else "top") if rotate else "center",
                       "rotation":(angle+(180 if dx<0 else 0))%360 if rotate else 0})
    return result
def review(wanted,observed):
    if len(wanted)!=len(observed):raise ValueError("label roster mismatch")
    counts={"position":0,"ha":0,"va":0,"rotation":0}
    bad=[]
    for i,(a,b) in enumerate(zip(wanted,observed)):
        if len(b["position"])!=2 or any(not math.isfinite(v) for v in (*b["position"],b["rotation"])):raise ValueError("nonfinite label observation")
        fields=[]
        if any(abs(x-y)>1e-6 for x,y in zip(a["position"],b["position"])):fields.append("position")
        for k in ("ha","va"):
            if a[k]!=b[k]:fields.append(k)
        if abs((a["rotation"]-b["rotation"]+180)%360-180)>1e-6:fields.append("rotation")
        for k in fields:counts[k]+=1
        if fields:bad.append(i)
    return {"accepted":not bad,"bad_labels":bad,"field_mismatches":counts}
