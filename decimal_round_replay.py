"""Compare native Arrow fixed-scale rounding against exact integer and Decimal oracles."""
from collections import defaultdict
from decimal import (Decimal, localcontext, ROUND_DOWN, ROUND_FLOOR,
                     ROUND_CEILING, ROUND_UP, ROUND_HALF_DOWN, ROUND_HALF_UP, ROUND_HALF_EVEN)
from itertools import product
import json
import pyarrow as pa
import pyarrow.compute as pc
from decimal_round_receipt import expected, review
from decimal_round_array import round_array,unscaled

MODES = {"towards_zero": ROUND_DOWN, "down": ROUND_FLOOR, "up": ROUND_CEILING,
         "towards_infinity": ROUND_UP, "half_towards_zero": ROUND_HALF_DOWN,
         "half_towards_infinity": ROUND_HALF_UP, "half_to_even": ROUND_HALF_EVEN}


def run():
    counts = defaultdict(lambda: dict(calls=0, values=0, wrong_calls=0, wrong_values=0))
    samples = []
    with localcontext() as c:
        c.prec = 110
        for typ, p in [(pa.decimal128, 38), (pa.decimal256, 76)]:
            for s in [2, 8, 18, p-2]:
                for nd in range(s):
                    coef = [str(sign*(whole*10**s+frac)) for sign, whole, frac in product(
                        (-1,1), (0,1,42), (0,1,10**s//2-1,10**s//2,10**s//2+1,10**s-1))]
                    vals = [Decimal(x).scaleb(-s) for x in coef]+[None]
                    a = pa.array(vals, type=typ(p,s))
                    for mode, dm in MODES.items():
                        plan = dict(precision=p, scale=s, ndigits=nd, mode=mode, coefficients=coef+[None])
                        want = expected(plan)
                        oracle = [str(int(x.quantize(Decimal(1).scaleb(-nd),rounding=dm).scaleb(s)))
                                  if x is not None else None for x in vals]
                        assert want == oracle
                        corrected = round_array(a,nd,mode)
                        assert corrected.type == a.type
                        assert [unscaled(x,s) for x in corrected.to_pylist()] == oracle
                        native = pc.round(a,ndigits=nd,round_mode=mode)
                        assert native.type == a.type
                        obs = [str(int(x.scaleb(s))) if x is not None else None for x in native.to_pylist()]
                        receipt = review(plan,obs)
                        r = counts[f"{p}/{s}/{mode}"]
                        r["calls"] += 1
                        r["values"] += len(obs)
                        r["wrong_calls"] += not receipt["matched"]
                        r["wrong_values"] += len(receipt["changed_indices"])
                        if not receipt["matched"] and len(samples)<8:
                            i=receipt["changed_indices"][0]
                            samples.append(dict(precision=p,scale=s,ndigits=nd,mode=mode,
                                                source=coef[i],expected=want[i],native=obs[i]))
    return dict(pyarrow=pa.__version__,counts=dict(counts),examples=samples)


if __name__=="__main__":
    print(json.dumps(run(), sort_keys=True, indent=2))
