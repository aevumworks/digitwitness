"""Write actual pandas/Arrow Parquet controls and independently verify them."""
import hashlib
import json
from datetime import timezone,timedelta
from pathlib import Path
import subprocess
import sys
import tempfile
import numpy as np
import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq
from extended_year_index import build_index
from extended_year_native import FIELDS,OFFSETS
from extended_year_parquet import review


def replay():
    results=[]
    with tempfile.TemporaryDirectory() as tmp:
        root=Path(tmp)
        for off in OFFSETS:
            ids=[f"archive-{i:03d}" for i in range(len(FIELDS))]
            approved={"offset_minutes":off,"rows":[{"id":i,"fields":list(r)} for i,r in zip(ids,FIELDS)]}
            plan=root/"approved.json";plan.write_text(json.dumps(approved),encoding="utf-8")
            pin=hashlib.sha256(plan.read_bytes()).hexdigest()
            index=build_index(FIELDS,off)
            good=pa.Table.from_pandas(pd.DataFrame({"id":ids,"when":index}),preserve_index=False)
            zone=timezone(timedelta(minutes=off))
            boxed=pd.array(list(index),dtype=pd.DatetimeTZDtype(unit="us",tz=zone))
            bad=pa.Table.from_pandas(pd.DataFrame({"id":ids,"when":boxed}),preserve_index=False)
            when=good["when"]
            other_zone="+03:00" if off==0 else "UTC"
            controls={"safe_index":good,
                      "boxed_scalar":bad,
                      "wrong_zone":good.set_column(1,"when",when.cast(pa.timestamp("us",tz=other_zone))),
                      "reversed_rows":good.take(pa.array(list(reversed(range(len(ids)))),type=pa.int64())),
                      "swapped_ticks":good.set_column(1,"when",when.take(pa.array([1,0,*range(2,len(ids))],type=pa.int64()))),
                      "missing_row":good.slice(0,len(ids)-1),
                      "wrong_unit":good.set_column(1,"when",when.cast(pa.timestamp("ms",tz=when.type.tz),safe=False))}
            for kind,table in controls.items():
                path=root/f"{off}-{kind}.parquet"
                pq.write_table(table,path,row_group_size=3)
                before=hashlib.sha256(path.read_bytes()).hexdigest()
                result=review(approved,path)
                cli=subprocess.run([sys.executable,"-B",str(Path(__file__).with_name("extended_year_parquet.py")),str(plan),str(path),"--approved-sha256",pin],capture_output=True,text=True,timeout=15)
                if cli.returncode!=int(not result["match"]) or json.loads(cli.stdout)!=result or hashlib.sha256(path.read_bytes()).hexdigest()!=before:
                    raise RuntimeError("CLI result or bytes mismatch")
                if kind=="safe_index" and not result["match"]:
                    raise RuntimeError("safe file failed")
                if kind not in ("safe_index","boxed_scalar") and result["match"]:
                    raise RuntimeError("independent negative control passed")
                results.append({"offset":off,"case":kind,**result})
    return {"pandas":pd.__version__,"numpy":np.__version__,"pyarrow":pa.__version__,"results":results}

if __name__=="__main__":
    print(json.dumps(replay(),sort_keys=True,separators=(",",":")))
