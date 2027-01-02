"""Generate a deterministic no-install CSV trial from captured native results."""
import hashlib
import io
import json
from pathlib import Path
import zipfile


def build():
    root=Path(__file__).resolve().parent
    files={name:(root/name).read_bytes() for name in (
        "LICENSE","classifier_threshold_csv.py","classifier_threshold_sweep.py",
        "classifier_file_trial.py")}
    manifest=[]
    for suffix in ("191","110"):
        capture=json.loads((root/f"classifier-file-trial-{suffix}.json").read_bytes())
        for case in capture["cases"]:
            prefix=f"{capture['version']}-{case['name']}"
            source=prefix+"-scores.csv";files[source]=case["scores_csv"].encode()
            for method,roster,code in (("roc","with-infinity",int(not case["roc_expected_match"])),
                                       ("confusion","finite",0)):
                actual=prefix+"-"+method+".csv";files[actual]=case[method+"_csv"].encode()
                manifest.append({"source":source,"actual":actual,"source_sha256":hashlib.sha256(files[source]).hexdigest(),
                                 "actual_sha256":hashlib.sha256(files[actual]).hexdigest(),
                                 "roster":roster,"expected_exit":code})
    files["manifest.json"]=json.dumps(manifest,sort_keys=True).encode()
    files["README.txt"]=b"Run python -S -B classifier_file_trial.py after extracting.\n12 previously captured native sklearn CSV deliveries, 8 accepted and 4 rejected.\nNo installation or model execution. See DigitWitness CLASSIFIER-THRESHOLD-RECEIPT.md for semantics.\n"
    out=io.BytesIO()
    with zipfile.ZipFile(out,"w",compression=zipfile.ZIP_STORED) as z:
        for name,data in sorted(files.items()):
            meta=zipfile.ZipInfo(name,(1980,1,1,0,0,0));meta.create_system=3;meta.external_attr=0o100644<<16
            z.writestr(meta,data)
    return out.getvalue()


if __name__=="__main__":
    import sys
    sys.stdout.buffer.write(build())
