"""Render a transparent comparison of native and source-derived label anchors."""
import argparse
import io
from pathlib import Path
from bar_error_label_receipt import expected_anchors,review

def render(target):
    import matplotlib
    matplotlib.use('Agg')
    from matplotlib import pyplot as plt
    from matplotlib.ticker import MultipleLocator
    matplotlib.rcParams.update({'svg.fonttype':'none','svg.hashsalt':'digitwitness-bar-label-figure','font.family':'DejaVu Sans'})
    f,axes=plt.subplots(1,2,figsize=(9.6,4.3),sharey=True)
    values=[10,20,30,40];errors=[1,2,3,4];centers=[0,1,2,3];plan={'orientation':'vertical','bars':[dict(center=c,base=0,value=v,error=[e,e] if c%2==0 else None) for c,v,e in zip(centers,values,errors)]}
    try:
        for i,ax in enumerate(axes):
            bars=ax.bar(centers,values,width=.55,color='#244c66',yerr=errors,error_kw={'errorevery':2,'capsize':5,'ecolor':'#172c3b'})
            labels=ax.bar_label(bars,padding=4,color='#b04329',fontweight='bold',fontsize=11)
            for j,label in enumerate(labels):label.set_gid(('native' if not i else 'control')+f'-label-{j}')
            raw=[[float(x) for x in a.xy] for a in labels]
            if i:
                for a,xy in zip(labels,expected_anchors(plan)):a.xy=tuple(xy);a.set_color('#17685b')
                if not review(plan,[[float(x) for x in a.xy] for a in labels])['accepted']:raise ValueError('control anchors mismatch')
            elif review(plan,raw)['accepted']:raise ValueError('native mismatch not present')
            ax.set_title(('Native label anchors','Source-derived anchors')[i],loc='left',fontsize=12,fontweight='bold',pad=10)
            ax.set_xticks(centers,['A','B','C','D']);ax.set_ylim(0,46);ax.set_axisbelow(True);ax.yaxis.set_major_locator(MultipleLocator(10));ax.grid(axis='y',color='#dce3e8',linewidth=.8)
            ax.spines[['top','right','left']].set_visible(False);ax.tick_params(length=0)
            if not i:
                for tick in ax.get_yticklabels():tick.set_gid('axis-value-'+tick.get_text())
        f.suptitle('Correct error bars, wrong label ownership',x=.09,y=.98,ha='left',fontsize=17,fontweight='bold')
        f.text(.09,.025,'Four positive bars; error bars shown only on A and C. Identical values and error geometry.',fontsize=9,color='#52616a')
        f.subplots_adjust(left=.09,right=.97,top=.83,bottom=.16,wspace=.18)
        buffer=io.BytesIO()
        f.savefig(buffer,format='svg',metadata={'Date':'2027-01-01T00:00:00','Creator':'DigitWitness deterministic synthetic comparison'})
        # Remove only renderer formatting whitespace at line ends.
        svg=b'\n'.join(line.rstrip(b' ') for line in buffer.getvalue().splitlines())+b'\n'
        with target.open('xb') as out:out.write(svg)
    finally:plt.close(f)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);a=p.parse_args()
    if a.out.exists():p.error('choose a new output file')
    render(a.out)
