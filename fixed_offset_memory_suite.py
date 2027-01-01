"""Run each memory observation in an independent CPython process."""
import json,subprocess,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parent

def replay():
    rows=[]
    for z in ("+01:00","-03:30","+00:00","UTC"):
        for mode in ("native","adapter") if z!="UTC" else ("native",):
            r=json.loads(subprocess.check_output([sys.executable,"-B",str(ROOT/"fixed_offset_native.py"),
                                                  "--zone="+z,"--mode",mode],text=True,timeout=30))
            # Bounds are intentionally wide; retained block counts are not
            # exact and do not measure retained bytes or process RSS.
            if z!="UTC" and mode=="native":
                assert r["block_delta"]>r["values"]*.8,r
            else:
                assert abs(r["block_delta"])<r["values"]*.05,r
            rows.append(r)
    return rows
if __name__=="__main__":print(json.dumps(replay(),sort_keys=True,indent=2))
