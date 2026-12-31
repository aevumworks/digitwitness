"""Shared-mask selection across distinct synthetic columns."""
import json
import platform
import statistics
import time
import tracemalloc

import numpy as np

rng = np.random.default_rng(84)
results = []
for n in (100_000, 1_000_000):
    for columns in (1, 4, 16):
        arrays = [np.arange(n, dtype=(np.float64 if j % 2 == 0 else np.int32)) + j
                  for j in range(columns)]
        for density in (0.05, 0.5, 0.95):
            mask = rng.random(n) < density

            def direct():
                return [x[mask] for x in arrays]

            def shared():
                indices = mask.nonzero()[0]
                return [x.take(indices) for x in arrays]

            a, b = direct(), shared()
            assert all(x.dtype == y.dtype and x.shape == y.shape and
                       x.tobytes() == y.tobytes() for x, y in zip(a, b))
            del a, b
            times = [[], []]
            methods = (direct, shared)
            for i in range(6):
                for j in ((0, 1) if i % 2 == 0 else (1, 0)):
                    t = time.perf_counter_ns()
                    output = methods[j]()
                    times[j].append(time.perf_counter_ns() - t)
                    del output
            peaks = []
            for method in methods:
                tracemalloc.start()
                output = method()
                peaks.append(tracemalloc.get_traced_memory()[1])
                tracemalloc.stop()
                del output
            results.append(dict(n=n, columns=columns, density=density,
                                selected=int(mask.sum()), direct_ns=statistics.median(times[0]),
                                shared_ns=statistics.median(times[1]), direct_peak=peaks[0],
                                shared_peak=peaks[1]))
print(json.dumps(dict(numpy=np.__version__, python=platform.python_version(),
                      system=platform.system(), machine=platform.machine(), rows=results), indent=2))
