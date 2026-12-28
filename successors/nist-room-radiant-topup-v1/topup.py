"""Exact extra-read certificates and chronological acquisition."""

from itertools import product

from risk_policy import HOUR
from trigger import MICRO


def vector(errors, cutoffs):
    return tuple(x for e, cutoff in zip(errors, cutoffs, strict=True)
                 for x in (abs(e), int(abs(e) > cutoff)))


def budgets(rows, hourly, rooms, baseline, margins):
    n = len(rows)
    cutoffs = [(hourly[room]["p95_K"] + margins[1]) * MICRO for room in rooms]
    ceilings = [bound for room in rooms
                for bound in (int((hourly[room]["MAE_K"] + margins[0]) * n * MICRO), n * 5 // 100)]
    costs = [0] * len(ceilings)
    gains = []
    selected = set(baseline)
    for time, (drivers, radiant) in rows.items():
        asked = time in selected
        old_cost = vector(radiant if asked else drivers, cutoffs)
        costs = [a + b for a, b in zip(costs, old_cost, strict=True)]
        if not asked:
            new_cost = vector(radiant, cutoffs)
            gains.append((time, tuple(a - b for a, b in zip(old_cost, new_cost, strict=True))))
    return ceilings, costs, gains


def hindsight(plan, ceilings, costs, gains):
    needed = [a - b for a, b in zip(costs, ceilings, strict=True)]
    bounds = []
    for axis, target in enumerate(needed):
        moved, n = 0, 0
        for increment in sorted((g[axis] for _, g in gains), reverse=True):
            if moved >= target:
                break
            moved += increment
            n += 1
        if moved < target:
            raise ValueError("The hourly comparator must meet its own allowances")
        bounds.append(n)
    lower = max(bounds)
    picked = [issue for issue, _ in gains]
    source = "all_skipped"
    if lower == 0:
        return {"lower_bound": 0, "coordinate_lower_bounds": bounds, "extra": [], "source": "no_additions"}
    for (a, b), c, d in product(plan["hindsight_mae_weights"], plan["hindsight_tail_weights_uK"],
                                plan["hindsight_tail_weights_uK"]):
        weights = (a, c, b, d)
        ordered = sorted(gains, key=lambda row: -sum(w * x for w, x in zip(weights, row[1], strict=True)))
        accum = [0] * 4
        for n, (_, change) in enumerate(ordered[:len(picked) - 1], 1):
            accum = [a + b for a, b in zip(accum, change, strict=True)]
            if all(a >= b for a, b in zip(accum, needed, strict=True)):
                picked = [issue for issue, _ in ordered[:n]]
                source = weights
                break
        if len(picked) == lower:
            break
    return {"lower_bound": lower, "coordinate_lower_bounds": bounds, "extra": sorted(picked), "source": source}


def additions(calendar, baseline, tape, risk, sample, mode, threshold, quota):
    if mode not in {"available_drivers", "gap_disagreement", "air_ramp"}:
        raise ValueError(f"Unknown request score {mode}")
    extra = []
    latest = None
    for index, (block, reserved) in enumerate(zip(calendar, baseline, strict=True), 1):
        allowance = index * quota.numerator // quota.denominator
        for issue in block:
            asked = issue == reserved
            if not asked and len(extra) < allowance and issue in tape:
                if mode == "available_drivers":
                    score = 0
                elif mode == "gap_disagreement":
                    score = risk(issue, latest)
                else:
                    prior = tape.get(issue - HOUR)
                    score = None if prior is None else max(
                        abs(a - b) for a, b in zip(tape[issue].start, prior.start, strict=True)
                    )
                if score is not None and score >= threshold * 1000:
                    extra.append(issue)
                    asked = True
            if asked and (reading := sample(issue)) is not None:
                latest = issue, reading
    return extra
