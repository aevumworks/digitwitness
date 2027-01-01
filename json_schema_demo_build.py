"""Build the synthetic 33-file delivery example from actual DuckDB 2.0.1."""
import hashlib
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import zipfile
import argparse
import shutil
import duckdb

HERE=Path(__file__).resolve().parent
def digest(b):return hashlib.sha256(b).hexdigest()
def body(obj): return (json.dumps(obj,sort_keys=True,indent=2,ensure_ascii=False)+"\n").encode()

def build(out):
    if duckdb.__version__!="2.0.1": raise ValueError("version pin")
    with TemporaryDirectory(prefix="json schema demo ") as tmp:
        root=Path(tmp);source=root/"source";source.mkdir()
        files={}
        for i in range(33):
            row={"id":i,"label":f"record-{i:02d}"}
            if i==32: row["extra"]="late-value"
            p=source/f"record-{i:02d}.jsonl"
            raw=(json.dumps(row,sort_keys=True,separators=(",",":"))+"\n").encode()
            p.write_bytes(raw);files[p.name]=digest(raw)
        plan=body({"id_column":"id","files":files})
        (root/"approved.json").write_bytes(plan)
        with duckdb.connect(":memory:") as con:
            for name,options in (("sampled",""),("full",", maximum_sample_files=-1, sample_size=-1"),
                                ("explicit",", columns={id:'BIGINT', label:'VARCHAR', extra:'VARCHAR'}")):
                cursor=con.execute("SELECT * FROM read_json(?, format='newline_delimited'"+options+") ORDER BY id",[[str(p) for p in sorted(source.iterdir())]])
                cols=[c[0] for c in cursor.description]
                rows=[dict(zip(cols,row)) for row in cursor.fetchall()]
                (root/f"{name}.json").write_bytes(body({"columns":cols,"rows":rows}))
        for name,h in files.items():
            if digest((source/name).read_bytes())!=h:raise ValueError("source mutated")
        for name in ("json_schema_roster.py","verify_json_schema_demo.py","LICENSE"):
            shutil.copyfile(HERE/name,root/name)
        (root/"README.md").write_text("Run python -S -B verify_json_schema_demo.py after extraction. Genuine DuckDB 2.0.1 captures: default sampling omits extra, full and explicit preserve the union. Invented records only.\n",encoding="utf-8",newline="\n")
        with zipfile.ZipFile(out,"x",compression=zipfile.ZIP_DEFLATED,compresslevel=9) as z:
            for p in sorted(root.rglob("*")):
                if p.is_file():
                    info=zipfile.ZipInfo(p.relative_to(root).as_posix(),date_time=(1980,1,1,0,0,0))
                    info.create_system=3;info.external_attr=0o100644<<16;info.compress_type=zipfile.ZIP_DEFLATED
                    z.writestr(info,p.read_bytes(),compress_type=zipfile.ZIP_DEFLATED,compresslevel=9)
        return digest(plan)

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("out",type=Path);a=p.parse_args();print(build(a.out))
