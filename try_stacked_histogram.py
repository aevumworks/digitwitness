"""Replay pinned native chart geometries with only the standard library."""
import hashlib,json,subprocess,sys,tempfile
from pathlib import Path
from stacked_histogram_fixture import contract,observations
from stacked_histogram_receipt import review

ROOT=Path(__file__).resolve().parent
PINS={"3108":"f9ed7801955d5499e4f601ccca99ea400580aeb7f7fd88ca6803760c453da99a",
      "3112":"2497cfed7fc5e4b979ad181d1f0efacc4ca42d1de4be35c633163e393b06bdc3"}
SELECT=[("vertical","bar","none",False),("vertical","bar","positive",False),
        ("horizontal","barstacked","negative",True),("horizontal","bar","per_bin",True),
        ("vertical","barstacked","zero",True)]
def key(c):return (c["orientation"],c["histtype"],c["bottom"],c["weighted"])
def sha(raw):return hashlib.sha256(raw).hexdigest()
def enc(value):return json.dumps(value,sort_keys=True,separators=(",",":")).encode()

def run():
    rows=[];totals=[]
    with tempfile.TemporaryDirectory(prefix="直方图 trial ") as td:
        root=Path(td);a,b=root/"approved.json",root/"observed.json"
        for tag,pin in PINS.items():
            raw=(ROOT/f"stacked-histogram-{tag}-observed.json").read_bytes()
            if sha(raw)!=pin:raise ValueError("native geometry pin mismatch")
            data=json.loads(raw);cases=data["cases"];index={key(c):c for c in cases}
            if len(cases)!=40 or len(index)!=40:raise ValueError("capture roster mismatch")
            wrong=negative=mismatches=0;items={}
            for c in cases:
                p=contract(c["weighted"],c["bottom"]);v=observations(c["actual"])
                r=review(p,v);expected=[[str(l),str(i)] for l,i in c["wrong_patches"]]
                if (r["changed_patches"]!=expected or r["matched"]!=c["matched"]
                    or len(r["negative_extent_patches"])!=c["negative_heights"] or not c["counts_correct"]):
                    raise ValueError("captured geometry mismatch")
                wrong+=len(r["changed_patches"]);negative+=len(r["negative_extent_patches"]);mismatches+=int(not r["matched"])
                items[key(c)]=(p,v,r)
            if (wrong,negative,mismatches)!=(264,36,24):raise ValueError("native summary mismatch")
            totals.append({"matplotlib":data["matplotlib"],"charts":40,"wrong_charts":mismatches,"wrong_patches":wrong,"negative_extents":negative})
            trial=[]
            for k in SELECT:
                p,v,r=items[k];trial.append((k[2],p,v,int(not r["matched"]),r["changed_patches"],[],0,False))
            p,v,_=items[SELECT[0]]
            trial.extend((("reordered",p,list(reversed(v)),0,[],[],0,False),
                          ("missing",p,v[:-1],1,[],[["2","3"]],0,False),
                          ("duplicate",p,v+v[:1],1,[],[],1,False),
                          ("wrong_pin",p,v,2,None,[],0,True)))
            for label,p,v,code,changed,missing,dups,wrong_pin in trial:
                approved,received=enc(p),enc(v);a.write_bytes(approved);b.write_bytes(received)
                q=subprocess.run([sys.executable,"-S","-B",str(ROOT/"stacked_histogram_receipt.py"),str(a),str(b),
                                  "--plan-sha256","0"*64 if wrong_pin else sha(approved)],capture_output=True,timeout=15)
                if q.returncode!=code or a.read_bytes()!=approved or b.read_bytes()!=received:raise ValueError("CLI verdict or input changed")
                if code!=2:
                    r=json.loads(q.stdout)
                    if (r["changed_patches"],r["missing_patches"],r["duplicate_occurrences"])!=(changed,missing,dups):
                        raise ValueError("CLI roster mismatch")
                rows.append({"matplotlib":data["matplotlib"],"case":label,"exit":code,
                             "changed_patch_count":len(changed) if changed is not None else None})
    return {"native_plots_this_run":0,"files_unchanged":True,"versions":2,"summary":totals,"cases":rows}
if __name__=="__main__":print(json.dumps(run(),sort_keys=True,indent=2))
