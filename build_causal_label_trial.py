"""Build deterministic no-install training-label review and pinned demo."""
import argparse
import json
from pathlib import Path
import zipfile
ENTRY=b'''import json,sys,zipfile
from causal_label_receipt import review,main
if sys.argv[1:]==["--demo"]:
    with zipfile.ZipFile(sys.argv[0]) as z:
        cases=json.loads(z.read("demo.json"))
    reports=[]
    for name,case in cases.items():
        r=review(case["input_ids"],case["attention_mask"],case["supervised_mask"],case["labels"],case["eos_id"])
        reports.append({"case":name,**r})
    print(json.dumps({"reports":reports},indent=2))
    raise SystemExit(0 if [r["matches"] for r in reports]==[False,True] else 1)
raise SystemExit(main())
'''
def build(out):
    root=Path(__file__).resolve().parent
    native=json.loads((root/'causal-label-observed.json').read_text())
    row=next(x for x in native['rows'] if x['native_review']['mismatches']['lost_eos'] and x['native_review']['mismatches']['unexpected_supervision'])
    data={k:row[k] for k in ('input_ids','attention_mask','supervised_mask')};data['eos_id']=1
    demo={'native':dict(data,labels=row['native_labels']),'control':dict(data,labels=row['control_labels'])}
    entries={'__main__.py':ENTRY,'demo.json':(json.dumps(demo,separators=(',',':'))+'\n').encode()}
    for name in ('causal_label_receipt.py','LICENSE'):entries[name]=(root/name).read_bytes()
    with zipfile.ZipFile(out,'w',compression=zipfile.ZIP_STORED) as z:
        for name,data in sorted(entries.items()):
            info=zipfile.ZipInfo(name,(1980,1,1,0,0,0));info.create_system=3;info.external_attr=0o100644<<16
            z.writestr(info,data)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('output',type=Path);build(p.parse_args().output)
