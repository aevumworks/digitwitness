"""Apply explicit approved bar label anchors after validating actual artist geometry."""
from math import isclose
from bisect import bisect_left
from bar_error_label_receipt import expected_anchors,scalar,review

def near(a,b):return isclose(scalar(float(a)),scalar(float(b)),rel_tol=0,abs_tol=1e-9)

def pair_near(a,b):
    return len(a)==len(b)==2 and all(near(x,y) for x,y in zip(a,b))

def repair_anchors(container,annotations,plan):
    from matplotlib.container import BarContainer
    from matplotlib.text import Annotation
    expected=expected_anchors(plan)
    if not isinstance(container,BarContainer) or container.orientation!=plan['orientation']:
        raise ValueError('matching native bar container required')
    bars=plan['bars'];vertical=container.orientation=='vertical'
    if len(container.patches)!=len(bars) or len(annotations)!=len(bars):raise ValueError('bar and annotation rosters differ')
    axis=container.patches[0].axes
    for patch,bar in zip(container.patches,bars):
        center=(patch.get_x()+patch.get_width()/2) if vertical else (patch.get_y()+patch.get_height()/2)
        base=patch.get_y() if vertical else patch.get_x()
        length=patch.get_height() if vertical else patch.get_width()
        if patch.axes is not axis or not all(near(x,bar[k]) for x,k in ((center,'center'),(base,'base'),(length,'value'))):
            raise ValueError('approved rectangle geometry differs')
    segments=[]
    for b in bars:
        if b['error'] is not None:
            c=b['center'];edge=b['base']+b['value'];lo,hi=b['error']
            segments.append([[c,edge-lo],[c,edge+hi]] if vertical else [[edge-lo,c],[edge+hi,c]])
    observed=[]
    if container.errorbar is not None:
        err=container.errorbar
        if err.has_yerr!=vertical or err.has_xerr==vertical or len(err.lines[2])!=1:raise ValueError('unsupported error artist')
        observed=err.lines[2][0].get_segments()
    if len(observed)!=len(segments):raise ValueError('approved error roster differs')
    # Sort by the error segment cross-coordinate, never by bar ordinal.
    cross=0 if vertical else 1
    def key(s):return float(s[0][cross])
    try:
        if any(not pair_near(a[0],b[0]) or not pair_near(a[1],b[1]) for a,b in zip(sorted(observed,key=key),sorted(segments,key=key))):raise ValueError('approved error positions differ')
    except (IndexError,TypeError):raise ValueError('unsupported segment geometry') from None
    indexed={}
    centers=sorted((float(bar['center']),i) for i,bar in enumerate(bars));keys=[c for c,_ in centers]
    for a in annotations:
        if not isinstance(a,Annotation) or a.axes is not axis or a.xycoords!='data' or len(a.xy)!=2:raise ValueError('explicit data-coordinate annotation required')
        position=float(a.xy[cross]);k=bisect_left(keys,position-1e-9)
        owners=[]
        while k<len(keys) and keys[k]<=position+1e-9:
            if near(position,keys[k]):owners.append(centers[k][1])
            k+=1
        if len(owners)!=1 or owners[0] in indexed:raise ValueError('ambiguous annotation owner')
        indexed[owners[0]]=a
    ordered=[indexed[i] for i in range(len(bars))]
    before=[[float(v) for v in a.xy] for a in ordered]
    old=review(plan,before);text=[a.get_text() for a in ordered]
    # All source and artist checks above must succeed before any mutation.
    for a,point in zip(ordered,expected):a.xy=tuple(point)
    after=review(plan,[[float(v) for v in a.xy] for a in ordered])
    if not after['accepted'] or text!=[a.get_text() for a in ordered]:raise ValueError('unexpected annotation control')
    return {'before':old,'after':after}
