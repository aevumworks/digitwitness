"""Ordinary local JSONL schema inference, with synthetic records only."""
import hashlib
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import duckdb
from json_schema_roster import review

def dump(value):
    return json.dumps(value,sort_keys=True,separators=(",",":"))

def run():
    results=[]
    with TemporaryDirectory(prefix="schema sample ") as tmp:
        root=Path(tmp)
        conn=duckdb.connect(":memory:")
        for files,rows,late in [(2,3,1),(32,1,31),(33,1,32),(40,1,39),(2,30,59),(2,12,23)]:
            names=[];records=[]
            for n in range(files):
                path=root/f"数据-{n:03d}.jsonl"
                rr=[]
                for j in range(rows):
                    rid=n*rows+j
                    row={"id":rid,"label":f"r{rid}"}
                    if rid==late: row["extra"]="late-value"
                    rr.append(row);records.append(row)
                path.write_text("".join(dump(x)+"\n" for x in rr),encoding="utf-8")
                names.append(str(path))
            before={name:hashlib.sha256(Path(name).read_bytes()).hexdigest() for name in names}
            for mode,opts in (("default",""),("limited",", maximum_sample_files=1, sample_size=8"),
                              ("complete",", maximum_sample_files=-1, sample_size=-1"),
                              ("explicit",", columns={id:'BIGINT', label:'VARCHAR', extra:'VARCHAR'}")):
                result={"files":files,"rows_per_file":rows,"late_id":late,"mode":mode}
                try:
                    cursor=conn.execute("SELECT * FROM read_json(?, format='newline_delimited'"+opts+") ORDER BY id",[names])
                    columns=[d[0] for d in cursor.description]
                    observed=cursor.fetchall()
                    data=[dict(zip(columns,entry)) for entry in observed]
                    expected=[{"id":x["id"],"label":x["label"],"extra":x.get("extra")} for x in records]
                    receipt=review({"id_column":"id","files":{Path(name).name:pin for name,pin in before.items()}},root,{"columns":columns,"rows":data})
                    if receipt["matched"]!=(data==expected): raise ValueError("independent receipt mismatch")
                    result.update({"receipt":receipt,"status":"returned","columns":columns,
                                   "row_count":len(data),"matching":data==expected,
                                   "late_value":data[late].get("extra"),
                                   "id_roster_matches":[x["id"] for x in data]==list(range(files*rows))})
                except duckdb.Error as e:
                    result.update({"status":type(e).__name__,"matching":False})
                if before!={name:hashlib.sha256(Path(name).read_bytes()).hexdigest() for name in names}:
                    raise ValueError("source files changed")
                results.append(result)
        conn.close()
    return {"duckdb":duckdb.__version__,"cases":results}
if __name__=="__main__":
    print(json.dumps(run(),sort_keys=True,indent=2))
