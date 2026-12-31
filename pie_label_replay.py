"""Actual native Matplotlib pie label artists; synthetic sector weights."""
import json
from itertools import product
from pie_label_receipt import expected,review
def replay():
    import matplotlib
    matplotlib.use("Agg")
    from matplotlib import pyplot as plt
    cases=[]
    for (weights,start,radius),center,ccw,rotate in product((([1,1,1,1],0,1),([1,1,2,4],13,2)),((0,0),(3,3),(-3,-3),(3,-3)),(False,True),(False,True)):
        wanted=expected(weights,center,radius,1.15,start,ccw,rotate)
        fig,ax=plt.subplots(figsize=(3,3),dpi=70)
        try:
            pie=ax.pie(weights,center=center,radius=radius,startangle=start,counterclock=ccw,labeldistance=None)
            labels=ax.pie_label(pie,[str(i) for i in range(len(weights))],distance=1.15,alignment="outer",rotate=rotate)
            def collect():
                return [{"position":list(t.get_position()),"ha":t.get_ha(),"va":t.get_va(),"rotation":t.get_rotation()} for t in labels]
            fig.canvas.draw()
            actual=collect()
            receipt=review(wanted,actual)
            for t,e in zip(labels,wanted):
                t.set_ha(e["ha"]);t.set_va(e["va"]);t.set_rotation(e["rotation"])
            fig.canvas.draw()
            controlled=review(wanted,collect())
            cases.append({"weights":weights,"start":start,"radius":radius,"center":center,"ccw":ccw,"rotate":rotate,
                          "native":receipt,"independent_artist_control":controlled})
        finally:plt.close(fig)
    return {"matplotlib":matplotlib.__version__,"cases":cases}
if __name__=="__main__":print(json.dumps(replay(),sort_keys=True))
