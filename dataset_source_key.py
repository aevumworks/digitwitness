"""Read-only content-addressed identity for an explicitly selected local dataset."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import stat

MAX_PLAN=128*1024
MAX_TOTAL=1024*1024*1024
HEX=re.compile(r"[0-9a-f]{64}\Z")
VERSION="digitwitness-dataset-input-v1"
RESERVED=re.compile(r"(?i)(?:con|prn|aux|nul|com[1-9¹²³]|lpt[1-9¹²³])(?:\..*)?\Z")


def canonical(value):
    return json.dumps(value,ensure_ascii=True,sort_keys=True,separators=(",",":"),allow_nan=False).encode("ascii")


def validate(plan):
    if type(plan) is not dict or set(plan)!={"loader","configuration","split","recipe_sha256","files"}:
        raise ValueError("explicit loader, config, split, recipe and ordered files")
    for key in ("loader","configuration","split"):
        value=plan[key]
        if type(value) is not str or not 1<=len(value)<=256 or "\x00" in value:
            raise ValueError("literal bounded identifier")
    if type(plan["recipe_sha256"]) is not str or not HEX.fullmatch(plan["recipe_sha256"]):
        raise ValueError("recipe SHA-256")
    files=plan["files"]
    if type(files) is not list or not 1<=len(files)<=1024:
        raise ValueError("file roster budget")
    seen=set()
    for name in files:
        if type(name) is not str or not 1<=len(name)<=1024 or any(ord(c)<32 or c in '\\:<>"|?*' for c in name):
            raise ValueError("portable relative path")
        if any(not p or p in (".","..") or p.endswith((".", " ")) or RESERVED.fullmatch(p) for p in name.split("/")) or name in seen:
            raise ValueError("unique explicit relative path")
        seen.add(name)
    return files


def selected(root,name):
    p=root
    for part in name.split("/"):
        p=p/part
        if p.is_symlink():
            raise ValueError("symlink outside profile")
    if not p.resolve(strict=True).is_relative_to(root):
        raise ValueError("outside root")
    if not p.is_file():
        raise ValueError("regular file required")
    return p


def version(s):
    return (s.st_dev,s.st_ino,s.st_size,s.st_mtime_ns,s.st_ctime_ns)


def capture(root,plan):
    names=validate(plan)
    root=Path(root).resolve(strict=True)
    if not root.is_dir():
        raise ValueError("root directory required")
    total=0
    rows=[]
    checks=[]
    for name in names:
        p=selected(root,name)
        before=p.stat()
        if not stat.S_ISREG(before.st_mode) or before.st_size>MAX_TOTAL-total:
            raise ValueError("file type or byte budget")
        h=hashlib.sha256()
        read=0
        with p.open("rb") as stream:
            for block in iter(lambda:stream.read(1024*1024),b""):
                read+=len(block);total+=len(block)
                if total>MAX_TOTAL:
                    raise ValueError("byte budget")
                h.update(block)
        if version(before)!=version(p.stat()) or read!=before.st_size:
            raise ValueError("file changed during read")
        checks.append((p,version(before)))
        rows.append({"path":name,"bytes":read,"sha256":h.hexdigest()})
    if any(version(p.stat())!=v or selected(root,name)!=p for (p,v),name in zip(checks,names)):
        raise ValueError("source changed during capture")
    identity={"profile":VERSION,"loader":plan["loader"],"configuration":plan["configuration"],
              "split":plan["split"],"recipe_sha256":plan["recipe_sha256"],"files":rows}
    return {"key_sha256":hashlib.sha256(canonical(identity)).hexdigest(),"identity":identity}


def unique(pairs):
    result={}
    for k,v in pairs:
        if k in result:
            raise ValueError("duplicate plan key")
        result[k]=v
    return result


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("root",type=Path);p.add_argument("plan",type=Path)
    p.add_argument("--require-plan-sha256",required=True)
    p.add_argument("--expected-key")
    a=p.parse_args()
    try:
        with a.plan.open("rb") as f:raw=f.read(MAX_PLAN+1)
        if len(raw)>MAX_PLAN or hashlib.sha256(raw).hexdigest()!=a.require_plan_sha256:
            raise ValueError("approval digest or budget")
        if a.expected_key is not None and not HEX.fullmatch(a.expected_key):
            raise ValueError("expected SHA-256")
        report=capture(a.root,json.loads(raw.decode("utf-8"),object_pairs_hook=unique))
        if a.expected_key is not None:
            report["matched"]=report["key_sha256"]==a.expected_key
    except (OSError,ValueError,TypeError,RecursionError):
        print(json.dumps({"status":"unavailable"}));return 2
    print(json.dumps(report,sort_keys=True))
    return int(report.get("matched") is False)


if __name__=="__main__":
    raise SystemExit(main())
