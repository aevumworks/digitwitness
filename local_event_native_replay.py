"""Actual pandas timezone removal versus explicit-fold recovery, no network."""
from datetime import datetime
from zoneinfo import ZoneInfo
from pathlib import Path
from tempfile import TemporaryDirectory
import hashlib
import json
import subprocess
import sys

import pandas as pd

HERE=Path(__file__).resolve().parent


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def replay():
    rows=[]
    with TemporaryDirectory() as tmp:
        p=Path(tmp)
        source=p/"local.csv"
        approved=p/"approved.csv"
        for i,(zone,parts,gap,seconds) in enumerate([
            ("America/New_York",(2025,11,2,1,30),"2025-03-09T02:30:00",3600),
            ("Europe/Berlin",(2025,10,26,2,30),"2025-03-30T02:30:00",3600),
            ("Australia/Lord_Howe",(2025,4,6,1,45),"2025-10-05T02:15:00",1800),
        ]):
            z=ZoneInfo(zone)
            a,b=[datetime(*parts,tzinfo=z,fold=f) for f in (0,1)]
            series=pd.Series([a,b])
            naive=series.dt.tz_localize(None)
            utc_naive=series.dt.tz_convert(None)
            assert series.nunique()==2 and naive.nunique()==1 and utc_naive.nunique()==2
            assert int((utc_naive.iloc[1]-utc_naive.iloc[0]).total_seconds())==seconds
            local=naive.iloc[0].isoformat()
            header="id,local_timestamp,zone,fold\n"
            base=header+f"a,{local},{zone},0\nb,{local},{zone},1\n"
            exact=("id,timestamp\na,"+a.isoformat()+"\nb,"+b.isoformat()+"\n").encode()
            approved.write_bytes(exact)
            def run(label, body, expected, reason=None):
                source.write_bytes(body.encode())
                dest=p/f"{i}-{label}.csv"
                q=subprocess.run([sys.executable,"-B",str(HERE/"local_event_resolve.py"),str(source),
                                  "--require-source-sha256",sha(source.read_bytes()),"--out",str(dest)],
                                 capture_output=True,timeout=15)
                assert q.returncode==expected,(label,q.stderr,q.stdout)
                r=json.loads(q.stdout)
                assert dest.exists()==(expected==0)
                if reason:assert r[reason]==1
                return dest
            accepted=run("explicit",base,0)
            q=subprocess.run([sys.executable,"-S","-B",str(HERE/"instant_receipt.py"),str(approved),
                              str(accepted),"--require-approved-sha256",sha(exact)],capture_output=True,timeout=15)
            assert q.returncode==0
            run("ambig",base.replace(f"b,{local},{zone},1",f"b,{local},{zone},"),1,"ambiguous")
            run("gap",header+f"a,{gap},{zone},\n",1,"gap")
            run("normal",header+f"a,2025-02-01T12:00:00,{zone},\n",0)
            run("invalid-fold",header+f"a,2025-02-01T12:00:00,{zone},1\n",1,"invalid_fold")
            rows.append({"zone":zone,"aware_distinct":2,"stripped_local_distinct":1,
                         "converted_utc_distinct":2,"utc_delta_seconds":seconds,
                         "explicit_fold_receipt_exit":q.returncode,"unresolved_cases_refused":3})
        assert accepted.exists()
        before=accepted.read_bytes()
        q=subprocess.run([sys.executable,"-B",str(HERE/"local_event_resolve.py"),str(source),
                          "--require-source-sha256",sha(source.read_bytes()),"--out",str(accepted)],
                         capture_output=True,timeout=15)
        assert q.returncode==2 and accepted.read_bytes()==before
        q=subprocess.run([sys.executable,"-B",str(HERE/"local_event_resolve.py"),str(source),
                          "--require-source-sha256","0"*64,"--out",str(p/"wrong-pin.csv")],
                         capture_output=True,timeout=15)
        assert q.returncode==2
        return {"pandas":pd.__version__,"cases":rows,"wrong_pin_exit":q.returncode,"existing_destination_exit":2,"network_requests":0}


if __name__=="__main__":print(json.dumps(replay(),sort_keys=True))
