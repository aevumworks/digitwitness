"""Observe actual private Matplotlib helpers, not full axis rendering."""
import hashlib,json,math
from collections import Counter
import matplotlib
import numpy as np
from matplotlib.ticker import _decade_less_equal,_decade_greater_equal
from log_power_receipt import review


def run():
    rows=[]
    for base in range(2,17):
        for exp in range(13):
            power=float(base**exp)
            for mode,x in [('below',math.nextafter(power,0)),('exact',power),('above',math.nextafter(power,math.inf))]:
                if not 1<=x<=2**48:continue
                lo=float(_decade_less_equal(x,base));hi=float(_decade_greater_equal(x,base))
                plan={'base':base,'x_hex':x.hex()}
                r=review(plan,{'lower_hex':lo.hex() if math.isfinite(lo) else None,'upper_hex':hi.hex() if math.isfinite(hi) else None})
                rows.append({'base':base,'exponent':exp,'position':mode,'report':r})
    return {'matplotlib':matplotlib.__version__,'numpy':np.__version__,'cases':len(rows),
            'lower_failures':dict(Counter(r['position'] for r in rows if not r['report']['lower_matches'])),
            'upper_failures':dict(Counter(r['position'] for r in rows if not r['report']['upper_matches'])),
            'rows_sha256':hashlib.sha256(json.dumps(rows,sort_keys=True,separators=(',',':')).encode()).hexdigest()}
if __name__=='__main__':print(json.dumps(run(),sort_keys=True,indent=2))
