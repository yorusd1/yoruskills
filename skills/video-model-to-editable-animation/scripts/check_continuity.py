"""Compare evaluated animation samples to independent timing and motion marks."""
import argparse
import json
import math
from itertools import groupby
from pathlib import Path


def number(value):
    if type(value) not in (float, int) or not math.isfinite(value):
        raise ValueError("Expected a finite number")
    return value


def point(value):
    x, y, z = value
    return number(x), number(y), number(z)


def span(pair, allow_hold=False):
    a, b = map(number, pair)
    if a > b or (a == b and not allow_hold):
        raise ValueError("Expected an increasing frame range")
    return a, b


def check(data):
    rows, plan, hz = data["samples"], data["phases"], number(data["hz"])
    if hz <= 0 or len(rows) < 2 or not plan:
        raise ValueError("Need sample rate, trace and reference phases")
    errors, review, measured = [], [], []
    for r in rows:
        if type(r["tick"]) is not int or not isinstance(r["action"], str) or not r["action"]:
            raise ValueError("Every sample needs an integer tick and action name")
        number(r["frame"])
    for p, q in zip(rows, rows[1:]):
        if q["tick"] != p["tick"] + 1:
            errors.append(["sample_gap_or_reorder", p["tick"], q["tick"]])

    groups = [(k, list(g)) for k, g in groupby(rows, key=lambda r: r["action"])]
    names = [k for k, _ in groups]
    if names != [p["action"] for p in plan]:
        errors.append(["phase_order", names])
    for (name, group), phase in zip(groups, plan):
        if name != phase["action"]:
            continue
        lo, hi = span(phase["frames"], allow_hold=True)
        step = number(phase.get("max_step", 1))
        if step <= 0:
            raise ValueError("max_step must be positive")
        first = group[0]["tick"]
        stats = dict(action=name, tick=first, observed=[group[0]["frame"], group[-1]["frame"]])
        measured.append(stats)
        if group[0]["frame"] > lo or group[-1]["frame"] < hi:
            errors.append(["incomplete_phase", name, first, lo, hi])
        for p, q in zip(group, group[1:]):
            d = q["frame"] - p["frame"]
            if d < 0 or (q["frame"] > lo and p["frame"] < hi and d > step + 1e-7):
                errors.append(["source_jump", name, q["tick"], p["frame"], q["frame"]])

        if "flight" in phase:
            air, earliest, latest = map(number, phase["flight"])
            if not lo <= air < earliest <= latest < hi:
                raise ValueError("Flight needs an airborne interval and recovery")
            flight = [r for r in group if air <= r["frame"] <= hi]
            if any(type(r["grounded"]) is not bool for r in flight):
                raise ValueError("grounded must be measured, true or false")
            landing = next((r["frame"] for r in flight if r["grounded"]), None)
            stats["landed"] = landing
            if (landing is None or not earliest <= landing <= latest
                    or not any(r["frame"] < earliest for r in flight)
                    or flight[-1]["frame"] <= landing
                    or any(not r["grounded"] for r in flight if r["frame"] >= landing)):
                errors.append(["flight_or_recovery", name, first, landing])

        if "stride" in phase:
            spec = phase["stride"]
            a, b = span(spec["frames"])
            expected = list(map(number, spec["changes"]))
            margin = number(spec.get("tolerance", 1))
            deadband = number(spec.get("deadband", 0))
            if not (lo <= a < b <= hi and expected and 0 <= margin and 0 <= deadband
                    and all(0 < v < w for v, w in zip(expected, expected[1:] + [math.inf]))):
                raise ValueError("Check stride interval, change ticks and tolerances")
            run = [r for r in group if a <= r["frame"] <= b]
            minimum = number(spec.get("min_distance", 0))
            if minimum < 0:
                raise ValueError("min_distance must be nonnegative")
            changes, side, stuck, distance = [], 0, 0, 0.
            for i, r in enumerate(run):
                lead = number(r["lead"])
                root = point(r["root"])
                if abs(lead) > deadband:
                    sign = 1 if lead > 0 else -1
                    if side and sign != side:
                        changes.append(r["tick"] - run[0]["tick"])
                    side = sign
                if i:
                    p = run[i-1]
                    frozen = abs(lead - p["lead"]) <= 1e-6 or r["frame"] == p["frame"]
                    travel = math.dist(root, p["root"])
                    distance += travel
                    stuck = stuck + 1 if frozen and travel > 1e-6 else 0
                    if stuck == 2:
                        errors.append(["frozen_travel", name, r["tick"]])
            stats["changes"] = changes
            stats["distance"] = distance
            if distance < minimum:
                errors.append(["short_travel", name, first, distance, minimum])
            if len(changes) != len(expected) or any(abs(x-y) > margin for x, y in zip(changes, expected)):
                errors.append(["stride_timing", name, first, changes, expected])

    # Check joins too. A flagged peak may be an authored cut or contact.
    peaks = {}
    for key, cfg in data.get("watch", {}).items():
        limit = number(cfg["max_speed"]) if "max_speed" in cfg else None
        angle = cfg["kind"] == "degrees"
        if (not angle and cfg["kind"] != "point") or (limit is not None and limit <= 0):
            raise ValueError("Expected point or degrees and a positive speed limit")
        if limit is None and "reversal_step" not in cfg:
            raise ValueError("Set max_speed, reversal_step or both")
        values = [(number if angle else point)(r[key]) for r in rows]
        peak = 0.
        threshold = cfg.get("reversal_step")
        if threshold is not None and number(threshold) <= 0:
            raise ValueError("reversal_step must be positive")
        previous = None
        previous_distance = 0.
        for p, q, row in zip(values, values[1:], rows[1:]):
            delta = (math.remainder(q-p, 360),) if angle else tuple(b-a for a,b in zip(p,q))
            distance = math.hypot(*delta)
            speed = distance * hz
            peak = max(peak, speed)
            if limit is not None and speed > limit:
                review.append(["speed", key, row["tick"], speed, limit])
            if (threshold is not None and previous is not None
                    and min(distance, previous_distance) > threshold
                    and sum(a*b for a,b in zip(delta, previous)) < 0):
                review.append(["reversal", key, row["tick"]-1, previous_distance, distance])
            previous, previous_distance = delta, distance
        peaks[key] = peak
    return dict(errors=errors, review=review, phases=measured, peak_speeds=peaks)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("trace", type=Path)
    args = parser.parse_args()
    try:
        report = check(json.loads(args.trace.read_text(encoding="utf-8-sig")))
    except (KeyError, OSError, TypeError, ValueError) as exc:
        parser.error(str(exc))
    print(json.dumps(report, allow_nan=False))
    raise SystemExit(1 if report["errors"] or report["review"] else 0)
