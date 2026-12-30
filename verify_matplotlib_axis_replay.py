"""Compare native chart replay evidence, allowing small display-coordinate drift."""
import json,math,sys
from pathlib import Path

def compare(expected,observed):
    if set(expected)!=set(observed) or any(expected[k]!=observed[k] for k in ("matplotlib","numpy")):
        return False
    a,b=expected["cases"],observed["cases"]
    if a.keys()!=b.keys():return False
    for key in a:
        if a[key].keys()!=b[key].keys():return False
        for field,value in a[key].items():
            actual=b[key][field]
            if field=="native_max_error_px":
                if not math.isclose(value,actual,rel_tol=0,abs_tol=1e-5):return False
            elif type(value) is not type(actual) or value!=actual:return False
    return True

if __name__=="__main__":
    expected,observed=[json.loads(Path(x).read_text(encoding="utf-8-sig")) for x in sys.argv[1:]]
    if not compare(expected,observed):raise SystemExit("native axis replay drift")
