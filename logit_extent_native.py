import json
import math
import warnings
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from logit_extent_receipt import logit_extent


def study():
    rows=[]
    for exponent in (6,12,16,17,20,40,100):
        for top in (0.99,1.0):
            for bottom in (False, True):
                values=([0.0] if bottom else [])+[10.**-exponent, 0.5, top]
                with warnings.catch_warnings():
                    warnings.simplefilter('ignore')
                    fig, ax=plt.subplots(figsize=(3,2))
                    line,=ax.plot(values)
                    ax.set_yscale('logit')
                    try:
                        fig.canvas.draw()
                        outcome='drawn'
                    except OverflowError:
                        outcome='overflow'
                    original=tuple(map(float,line.get_ydata()))
                    plan=logit_extent(values)
                    ax.set_ylim(plan.lower,plan.upper)
                    fig.canvas.draw()
                    lo,hi=map(float,ax.get_ylim())
                    assert 0<lo<hi<1 and all(lo<=p<=hi for p in values if 0<p<1)
                    assert tuple(line.get_ydata())==original
                    rows.append(dict(exponent=exponent,top=top,bottom=bottom,native=outcome,
                                     limits=[lo,hi],zeros=plan.zeros,ones=plan.ones,interior=plan.interior))
                    plt.close(fig)
    return dict(matplotlib=matplotlib.__version__, rows=rows, failures=sum(r['native']=='overflow' for r in rows))

if __name__=='__main__':
    print(json.dumps(study(),sort_keys=True,separators=(',',':')))
