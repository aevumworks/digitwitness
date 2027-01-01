"""Measure native bar-label anchor ownership with sparse error bars."""
import itertools,json
from bar_error_label_receipt import expected_anchors,review
from bar_error_label_adapter import repair_anchors

def run():
    import matplotlib
    matplotlib.use('Agg')
    from matplotlib import pyplot as plt
    f,ax=plt.subplots();rows=[]
    try:
        for orient,n,selection,signed in itertools.product(('vertical','horizontal'),(3,7,9),((0,1),(0,2),(1,2),(2,3)),(False,True)):
            ax.clear();centers=[i*i+2*i for i in range(n)]
            values=[(10+3*i)*(-1 if signed and i%2 else 1) for i in range(n)]
            lows=[i+1 for i in range(n)];highs=[2*i+1 for i in range(n)];bases=[2*i for i in range(n)]
            selected=set(range(selection[0],n,selection[1]))
            plan={'orientation':orient,'bars':[dict(center=c,base=b,value=v,error=[lo,hi] if i in selected else None) for i,(c,b,v,lo,hi) in enumerate(zip(centers,bases,values,lows,highs))]}
            if orient=='vertical':bars=ax.bar(centers,values,bottom=bases,yerr=[lows,highs],error_kw={'errorevery':selection})
            else:bars=ax.barh(centers,values,left=bases,xerr=[lows,highs],error_kw={'errorevery':selection})
            segments=[[[float(x),float(y)] for x,y in s] for s in bars.errorbar.lines[2][0].get_segments()]
            expected_segments=[]
            for i in sorted(selected):
                edge=bases[i]+values[i];lo=edge-lows[i];hi=edge+highs[i];c=centers[i]
                expected_segments.append([[c,lo],[c,hi]] if orient=='vertical' else [[lo,c],[hi,c]])
            annotations=ax.bar_label(bars);observed=[[float(v) for v in a.xy] for a in annotations]
            r=review(plan,observed);expected=expected_anchors(plan)
            # Explicit source-derived anchor assignment; keep bar and label text intact.
            labels=[a.get_text() for a in annotations]
            adapter=repair_anchors(bars,list(reversed(annotations)),plan)
            if adapter['before']!=r:raise ValueError('adapter before receipt differs')
            corrected=review(plan,[[float(v) for v in a.xy] for a in annotations])
            if labels!=[a.get_text() for a in annotations] or not corrected['accepted']:raise ValueError('anchor control changed label text')
            rows.append(dict(orientation=orient,n=n,selection=list(selection),signed=signed,
                             error_segments_match=segments==expected_segments,receipt=r,corrected=corrected['accepted']))
    finally:plt.close(f)
    return dict(matplotlib=matplotlib.__version__,rows=rows)
if __name__=='__main__':print(json.dumps(run(),sort_keys=True,indent=2))
