"""Actual Python datetime fold equality and subtraction versus UTC instant."""
from datetime import datetime, timezone
import hashlib
import json
from zoneinfo import ZoneInfo
from instant_receipt import review


def replay():
    results = []
    for name, date, seconds in [
        ("America/New_York", (2025,11,2,1,30), 3600),
        ("Europe/Berlin", (2025,10,26,2,30), 3600),
        ("Australia/Lord_Howe", (2025,4,6,1,45), 1800),
    ]:
        zone = ZoneInfo(name)
        a, b = [datetime(*date,tzinfo=zone,fold=f) for f in (0,1)]
        delta = int((b.astimezone(timezone.utc)-a.astimezone(timezone.utc)).total_seconds())
        assert a == b and len({a,b}) == 1 and (b-a).total_seconds() == 0 and delta == seconds
        raw = ("id,timestamp\nfirst,"+a.isoformat()+"\nsecond,"+b.isoformat()+"\n").encode()
        observed = ("id,timestamp\nfirst,"+a.isoformat()+"\nsecond,"+a.isoformat()+"\n").encode()
        exact = review(raw,raw,hashlib.sha256(raw).hexdigest())
        drift = review(raw,observed,hashlib.sha256(raw).hexdigest())
        assert exact["matched"] and drift["changed_instant"] == 1 and not drift["matched"]
        results.append({"zone": name,"wall_equality":True,"wall_delta_seconds":0,
                        "utc_delta_seconds":delta,"distinct_native_keys":1,
                        "receipt_detected_change":True})
    return {"cases":results,"network_requests":0}


if __name__=="__main__":
    print(json.dumps(replay(),sort_keys=True))
