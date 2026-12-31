"""Replay exact native artist captures using only the Python standard library."""
import hashlib,json,subprocess,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parent
PINS={"3110":"df96a18e5a205585da54045439a81fcd7f5106f45f0fb600e4691fc73b7227d5",
      "3112":"26aab9f3fe9d8417af6fddfefbd5840ac1827029f1ef5a796016b4ee0f937bb0"}

def replay():
    rows=[]
    for tag,sha in PINS.items():
        fixture=ROOT/f"visual-chart-{tag}-captured.json"
        raw=fixture.read_bytes()
        if hashlib.sha256(raw).hexdigest()!=sha:raise ValueError("native capture pin")
        capture=json.loads(raw)
        version=capture["matplotlib"]
        good,bad=capture["good"],capture["bad"]
        bad_by_id={r["id"]:r for r in bad}
        if set(bad_by_id)!={r["id"] for r in good}:raise ValueError("capture roster")
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)/"图表 验收";root.mkdir()
            p=root/"原计划.json";o=root/"实际观察.json"
            plan=json.dumps(capture["plan"],sort_keys=True).encode()
            p.write_bytes(plan);pin=hashlib.sha256(plan).hexdigest()
            cmd=[sys.executable,"-E","-S","-B",str(ROOT/"visual_chart_review.py"),str(p),str(o),"--plan-sha256",pin]
            cases=[("captured-control",good,False),("captured-wrong",bad,False)]
            for selected in ("flow","area","pie"):
                cases.append(("only-"+selected,[bad_by_id[selected] if r["id"]==selected else r for r in good],False))
            cases.extend([("reordered",good[::-1],False),("missing",good[:-1],False),
                          ("wrong-pin",good,True),("duplicate",good+good[:1],False),
                          ("wrong-kind",[dict(good[0],kind="pie-label")]+good[1:],False)])
            for name,obs,stale in cases:
                source=json.dumps(obs,sort_keys=True).encode();o.write_bytes(source)
                args=cmd.copy()
                if stale:args[-1]="0"*64
                q=subprocess.run(args,capture_output=True,timeout=15)
                if p.read_bytes()!=plan or o.read_bytes()!=source or fixture.read_bytes()!=raw:raise AssertionError("input changed")
                r=json.loads(q.stdout) if q.stdout else None
                rows.append({"matplotlib":version,"case":name,"exit":q.returncode,
                             "bad_ids":None if r is None else [x["id"] for x in r["rows"] if not x["receipt"]["accepted"]],
                             "missing_ids":None if r is None else r["missing_ids"]})
    return {"native_draws_this_run":0,"captures_unchanged":True,"rows":rows}
if __name__=="__main__":print(json.dumps(replay(),sort_keys=True))
