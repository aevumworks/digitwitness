"""Synthetic local snapshot identity controls; no actual cache or dataset API."""
import hashlib
import json
import os
from pathlib import Path
import tempfile

from dataset_source_key import capture


def replay():
    rows=[]
    with tempfile.TemporaryDirectory() as d:
        root=Path(d)
        a,b=root/"first"/"data",root/"second"/"data"
        a.mkdir(parents=True);b.mkdir(parents=True)
        for i in range(4):
            original=(f'{{"id":{i},"label":"red"}}\n').encode()
            different=original.replace(b"red",b"tan")
            for folder in (a,b):
                (folder/"part.jsonl").write_bytes(original)
                (folder/"extra.jsonl").write_bytes(b'{"id":100,"label":"other"}\n')
            plan={"loader":"example-jsonl/1","configuration":"demo","split":"test",
                  "recipe_sha256":hashlib.sha256(b"literal record projection").hexdigest(),
                  "files":["part.jsonl","extra.jsonl"]}
            key=capture(a,plan)["key_sha256"]
            for mode in ("relocation","mtime_only","same_size_edit","content_restore","reordered_files",
                         "other_split","other_configuration","other_recipe","other_loader"):
                q=dict(plan)
                if mode=="mtime_only":
                    os.utime(b/"part.jsonl",(1700000000,1700000000))
                elif mode=="same_size_edit":
                    (b/"part.jsonl").write_bytes(different)
                    os.utime(b/"part.jsonl",(1700000000,1700000000))
                elif mode=="content_restore":
                    (b/"part.jsonl").write_bytes(original)
                elif mode=="reordered_files":
                    q["files"]=plan["files"][::-1]
                elif mode=="other_split":
                    q["split"]="train"
                elif mode=="other_configuration":
                    q["configuration"]="other"
                elif mode=="other_recipe":
                    q["recipe_sha256"]=hashlib.sha256(b"different projection").hexdigest()
                elif mode=="other_loader":
                    q["loader"]="example-jsonl/2"
                observed=capture(b,q)["key_sha256"]
                rows.append({"trial":i,"mode":mode,"matched":key==observed,"source_key":key,"observed_key":observed})
    return {"cases":rows}


if __name__=="__main__":
    print(json.dumps(replay(),sort_keys=True,indent=2))
