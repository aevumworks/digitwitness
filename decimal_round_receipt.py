"""Independent fixed-scale decimal rounding acceptance (no Arrow dependency)."""
import argparse
from pathlib import Path
import hashlib
import json
import re
from scalar_table_search import read

MODES = frozenset(("towards_zero", "towards_infinity", "down", "up",
                   "half_towards_zero", "half_towards_infinity", "half_to_even"))
MAX_ROWS = 100000


def coefficient(value, precision):
    if value is None:
        return None
    if (type(value) is not str or len(value) > precision + 1
            or not re.fullmatch(r"0|-?[1-9][0-9]*", value)
            or len(value.lstrip("-")) > precision):
        raise ValueError("canonical decimal coefficient required")
    return int(value)


def expected(plan):
    if type(plan) is not dict or set(plan) != {"precision", "scale", "ndigits", "mode", "coefficients"}:
        raise ValueError("explicit decimal contract")
    p, s, n, mode, values = (plan[k] for k in ("precision", "scale", "ndigits", "mode", "coefficients"))
    if (any(type(x) is not int for x in (p, s, n)) or not 1 <= p <= 76
            or not 0 <= n <= s <= p or type(mode) is not str or mode not in MODES
            or type(values) is not list or len(values) > MAX_ROWS):
        raise ValueError("bounded fixed-scale decimal contract")
    unit = 10 ** (s - n)
    result = []
    for v in values:
        x = coefficient(v, p)
        if x is None:
            result.append(None)
            continue
        q, r = divmod(abs(x), unit)
        inc = False
        if r:
            if mode == "towards_infinity":
                inc = True
            elif mode == "down":
                inc = x < 0
            elif mode == "up":
                inc = x > 0
            elif mode.startswith("half_"):
                inc = 2*r > unit or (2*r == unit and (
                    mode == "half_towards_infinity" or (mode == "half_to_even" and q % 2 == 1)))
        y = (q + inc) * unit * (-1 if x < 0 else 1)
        if abs(y) >= 10**p:
            raise ValueError("rounded result outside declared precision")
        result.append(str(y))
    return result


def review(plan, observed):
    want = expected(plan)
    if type(observed) is not list or len(observed) > MAX_ROWS:
        raise ValueError("bounded observed coefficients")
    for v in observed:
        coefficient(v, plan["precision"])
    return {"matched": want == observed, "expected_coefficients": want,
            "changed_indices": [i for i, (a, b) in enumerate(zip(want, observed)) if a != b],
            "missing": max(0, len(want)-len(observed)), "extra": max(0, len(observed)-len(want))}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("plan", type=Path)
    p.add_argument("observed", type=Path)
    p.add_argument("--plan-sha256", required=True)
    a = p.parse_args()
    try:
        raw, plan = read(a.plan)
        if hashlib.sha256(raw).hexdigest() != a.plan_sha256:
            raise ValueError("approved plan pin")
        _, observed = read(a.observed)
        r = review(plan, observed)
    except (ValueError, TypeError, OSError, RecursionError, OverflowError):
        p.exit(2, "decimal evidence unavailable\n")
    print(json.dumps(r, sort_keys=True))
    return int(not r["matched"])


if __name__ == "__main__":
    raise SystemExit(main())
