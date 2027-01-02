"""Benchmark just pair generation, not the independent post-delivery review."""
import hashlib
import json
import statistics
import time

from mixed_numeric_join import pairs
from mixed_numeric_join_stage import integer_pairs


def main():
    base=2**53
    plan=dict(how="left",
              left=[dict(id=f"L{i}",key=base+i) for i in range(100000)],
              right=[dict(id=f"R{i}",key=(float(base+i) if i%2 else i+0.5).hex())
                     for i in range(100000)])
    timings={"rational":[],"integral":[]}
    hashes=set()
    count=None
    for trial in range(5):
        methods=[("rational",pairs),("integral",integer_pairs)]
        if trial%2:
            methods.reverse()
        for label,func in methods:
            start=time.perf_counter()
            rows=list(func(plan))
            timings[label].append(time.perf_counter()-start)
            raw=json.dumps(rows,separators=(",",":")).encode()
            hashes.add(hashlib.sha256(raw).hexdigest())
            count=len(rows)
    if len(hashes)!=1:
        raise ValueError("pair identity differs")
    print(json.dumps(dict(rows_each_side=100000,output_pairs=count,sha256=hashes.pop(),
                          trials=timings,median={k:statistics.median(v) for k,v in timings.items()}),indent=2))


if __name__=="__main__":
    main()
