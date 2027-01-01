"""Compare exact integer and Fraction label computation on one local roster."""
from fractions import Fraction
import hashlib
import json
import math
import random
import statistics
import time
from equal_width_binary64 import assign


def run():
    rng=random.Random(91)
    values=[math.ldexp(rng.uniform(-1,1),rng.randint(-1073,1023)) for _ in range(100_000)]
    bins=128

    def oracle():
        lo,hi=map(Fraction.from_float,(min(values),max(values)))
        span=hi-lo
        return [min(bins-1,q.numerator//q.denominator) for x in values
                for q in [(Fraction.from_float(x)-lo)*bins/span]]

    def bench(fn):
        times=[]
        digests=[]
        for _ in range(3):
            start=time.perf_counter()
            labels=fn()
            times.append(time.perf_counter()-start)
            digests.append(hashlib.sha256(json.dumps(labels,separators=(",",":")).encode()).hexdigest())
        if len(set(digests))!=1:
            raise RuntimeError("label digest changed across replays")
        return dict(median_seconds=statistics.median(times),sha256=digests[0],durations=times)

    integer,fraction=bench(lambda:assign(values,bins)),bench(oracle)
    if integer["sha256"]!=fraction["sha256"]:
        raise RuntimeError("independent labels differ")
    return dict(samples=len(values),bins=bins,integer=integer,fraction=fraction,
                speedup=fraction["median_seconds"]/integer["median_seconds"])


if __name__=="__main__":
    print(json.dumps(run(),indent=2))
