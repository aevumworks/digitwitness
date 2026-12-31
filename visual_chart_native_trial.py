"""Actual Matplotlib artist capture, separate approved plan and read-only gate."""
import json,hashlib,subprocess,sys,tempfile
from pathlib import Path
def replay(capture_only=False):
    import matplotlib
    matplotlib.use("Agg")
    import numpy as np
    from matplotlib import pyplot as plt,colors
    from matplotlib.path import Path as MplPath
    from pie_label_receipt import expected
    # Source intent, constructed before any artist exists.
    x=np.arange(5,dtype=float);X,Y=np.meshgrid(x,x)
    field=X+Y+1; layers=[[1,2,None,4,5],[2,1,2,1,2]]
    plan={"charts":[{"id":"flow","kind":"stream-norm","approved":{"values":field.ravel().tolist(),"mode":"log","vmin":None,"vmax":None}},
                    {"id":"area","kind":"stack-area","approved":{"layers":layers}},
                    {"id":"pie","kind":"pie-label","approved":{"weights":[1,1,1,1],"center":[3,3],"radius":1,"distance":1.15,"start":0,"ccw":True,"rotate":True}}]}
    def capture(good):
        result=[]
        f,a=plt.subplots()
        try:
            n=colors.LogNorm(vmin=1,vmax=9) if good else colors.LogNorm()
            a.streamplot(x,x,np.ones_like(X),np.full_like(X,.4),color=field,norm=n)
            f.canvas.draw()
            result.append({"id":"flow","kind":"stream-norm","observed":[float(n.vmin),float(n.vmax)]})
        finally:plt.close(f)
        f,a=plt.subplots()
        try:
            if good:
                source=np.array([[np.nan if v is None else v for v in row] for row in layers])
            else:
                source=[np.ma.array([99 if v is None else v for v in row],mask=[v is None for v in row]) for row in layers]
            artists=a.stackplot(x,*source)
            f.canvas.draw()
            paths=[[[[float(v[0]),float(v[1])] for i,v in enumerate(p.vertices) if p.codes is None or p.codes[i]!=MplPath.CLOSEPOLY] for p in art.get_paths()] for art in artists]
            result.append({"id":"area","kind":"stack-area","observed":paths})
        finally:plt.close(f)
        f,a=plt.subplots()
        try:
            c=a.pie([1,1,1,1],center=(3,3),labeldistance=None)
            labels=a.pie_label(c,list("abcd"),distance=1.15,alignment="outer",rotate=True)
            if good:
                for t,e in zip(labels,expected(**plan["charts"][2]["approved"])):
                    t.set_ha(e["ha"]);t.set_va(e["va"]);t.set_rotation(e["rotation"])
            f.canvas.draw()
            result.append({"id":"pie","kind":"pie-label","observed":[{"position":list(t.get_position()),"ha":t.get_ha(),"va":t.get_va(),"rotation":t.get_rotation()} for t in labels]})
        finally:plt.close(f)
        return result
    good=capture(True);bad=capture(False)
    if capture_only:
        def canonical(value):
            if type(value) is float:return round(value,9)
            if isinstance(value,list):return [canonical(x) for x in value]
            if isinstance(value,dict):return {k:canonical(v) for k,v in value.items()}
            return value
        return canonical({"matplotlib":matplotlib.__version__,"plan":plan,"good":good,"bad":bad})
    with tempfile.TemporaryDirectory() as d:
        root=Path(d)/"报告 验收";root.mkdir();p=root/"approved.json";o=root/"observed.json"
        raw=json.dumps(plan,sort_keys=True).encode();p.write_bytes(raw);pin=hashlib.sha256(raw).hexdigest()
        cli=Path(__file__).resolve().parent/"visual_chart_review.py"
        base=[sys.executable,"-S","-B",str(cli),str(p),str(o),"--plan-sha256",pin]
        rows=[]
        for name,obs,stale in (("native-control",good,False),("native-wrong",bad,False),("reordered",good[::-1],False),("missing",good[:-1],False),("wrong-pin",good,True),("duplicate",good+good[:1],False)):
            source=json.dumps(obs).encode();o.write_bytes(source);cmd=base.copy()
            if stale:cmd[-1]="0"*64
            run=subprocess.run(cmd,capture_output=True,timeout=15)
            if p.read_bytes()!=raw or o.read_bytes()!=source:raise AssertionError("input changed")
            r=json.loads(run.stdout) if run.stdout else None
            rows.append({"name":name,"exit":run.returncode,"accepted":None if r is None else r["accepted"],
                         "bad_ids":None if r is None else [x["id"] for x in r["rows"] if not x["receipt"]["accepted"]],
                         "missing_ids":None if r is None else r["missing_ids"],"inputs_unchanged":True})
    return {"matplotlib":matplotlib.__version__,"rows":rows}
if __name__=="__main__":
    import argparse
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--capture",action="store_true");a=p.parse_args()
    print(json.dumps(replay(capture_only=a.capture),sort_keys=True))
