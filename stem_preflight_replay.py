"""Native Agg checks on invented numeric data, with no plot-file mutation."""
import json
import warnings
from stem_preflight import draw_numeric_stem


def replay():
    import matplotlib as mpl
    mpl.use("Agg")
    import matplotlib.pyplot as plt
    import numpy as np

    def inventory(ax):
        return (len(ax.lines), len(ax.collections), len(ax.containers), tuple(ax.dataLim.bounds))
    failures = orphaned = skipped = rejected = exact = 0
    for orientation in ("vertical", "horizontal"):
        for preexisting in (False, True):
            fig, ax = plt.subplots()
            if preexisting:
                ax.plot([10, 20], [30, 40])
            baseline = inventory(ax)
            for _ in range(64):
                try:
                    ax.stem([], [], orientation=orientation)
                except ValueError:
                    failures += 1
            orphaned += len(ax.collections) - baseline[1]
            plt.close(fig)
            fig, ax = plt.subplots()
            if preexisting:
                ax.plot([10, 20], [30, 40])
            baseline = inventory(ax)
            for _ in range(64):
                if draw_numeric_stem(ax, [], [], orientation=orientation) is not None or inventory(ax) != baseline:
                    raise AssertionError("empty adapter mutated axes")
                skipped += 1
            for x, y, kw in (([], [1], {}), ([1], [float("nan")], {}), ([[1]], [2], {}),
                         (np.ma.array([1], mask=[True]), [1], {}), (["1"], [1], {}),
                         ([1], [2], {"bottom": float("inf")}), ([1], [2], {"bottom": 10**500}),
                         ([1], [2], {"label": 1})):
                try:
                    draw_numeric_stem(ax, x, y, orientation=orientation, **kw)
                except ValueError:
                    rejected += 1
                    if inventory(ax) != baseline:
                        raise AssertionError("invalid preflight mutated axes")
                else:
                    raise AssertionError("invalid accepted")
            actual = draw_numeric_stem(ax, [2, 5], [7, -3], orientation=orientation, bottom=1, label="series")
            ref, other = plt.subplots()
            if preexisting:
                other.plot([10, 20], [30, 40])
            expected = other.stem([2, 5], [7, -3], orientation=orientation, bottom=1, label="series")
            if not (np.array_equal(actual.markerline.get_xydata(), expected.markerline.get_xydata())
                    and np.array_equal(actual.baseline.get_xydata(), expected.baseline.get_xydata())
                    and np.array_equal(actual.stemlines.get_segments(), expected.stemlines.get_segments())
                    and actual.get_label() == expected.get_label() and inventory(ax) == inventory(other)):
                raise AssertionError("native nonempty contract differs")
            exact += 1
            plt.close(fig)
            plt.close(ref)
    return {"matplotlib": mpl.__version__, "native_empty_errors": failures,
            "native_orphan_collections": orphaned, "skipped_unchanged": skipped,
            "invalid_rejected_unchanged": rejected, "nonempty_native_exact": exact}


if __name__ == "__main__":
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        print(json.dumps(replay(), sort_keys=True))
