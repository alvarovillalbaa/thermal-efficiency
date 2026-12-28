"""Estimate bounded bias from released base forecast residuals."""

from collections import defaultdict, deque
from datetime import datetime, timedelta
from fractions import Fraction
from hashlib import sha256
from typing import NamedTuple


HOUR = timedelta(hours=1)
MICRO = 1_000_000


class Point(NamedTuple):
    issue: datetime
    low_power: bool
    error: int


def candidates(plan):
    return [("uncorrected", "0")] + [
        (method, gain) for method in plan["candidate_methods"] for gain in plan["candidate_gains"]
    ]


def median_twice(values, minimum):
    if len(values) < minimum:
        return 0
    ordered = sorted(values)
    return ordered[len(ordered) // 2] + ordered[(len(ordered) - 1) // 2]


def corrections(points, lead, lag, policies, plan):
    if lead < 1 or lag < 1 or any(left.issue >= right.issue for left, right in zip(points, points[1:])):
        raise ValueError("positive lead and latency with strictly increasing issues required")
    offset = (lead + lag) * HOUR
    limit = 2 * plan["correction_limit_microK"]
    gains = {key: Fraction(key[1]) / 2 for key in policies}
    recent, long = deque(), deque()
    result = {key: [] for key in policies}
    donor = 0
    for point in points:
        while donor < len(points) and points[donor].issue + offset <= point.issue:
            sample = points[donor]
            entry = (sample.issue + offset, sample.low_power, sample.error)
            recent.append(entry)
            long.append(entry)
            donor += 1
        for history, width in ((recent, 24), (long, 168)):
            boundary = point.issue - width * HOUR
            while history and history[0][0] <= boundary:
                history.popleft()
        pooled = median_twice([error for _, _, error in long], plan["pooled_median_minimum"])
        same = [error for _, low, error in long if low == point.low_power]
        bias_twice = {
            "uncorrected": 0,
            "latest24": 2 * recent[-1][2] if recent else 0,
            "median24": median_twice([error for _, _, error in recent], plan["pooled_median_minimum"]),
            "median168": pooled,
            "regime168": median_twice(same, plan["regime_median_minimum"])
            if len(same) >= plan["regime_median_minimum"] else pooled,
        }
        for key in policies:
            clipped_twice = max(-limit, min(limit, bias_twice[key[0]]))
            result[key].append(round(clipped_twice * gains[key]))
    return result


def score(points, offsets):
    days = defaultdict(int)
    base_abs = corrected_abs = base_signed = corrected_signed = updated = 0
    tape = sha256()
    for point, offset in zip(points, offsets, strict=True):
        base = point.error
        corrected = base - offset
        base_abs += abs(base)
        corrected_abs += abs(corrected)
        base_signed += base
        corrected_signed += corrected
        updated += offset != 0
        days[point.issue.date()] += abs(corrected) - abs(base)
        tape.update(f"{point.issue.isoformat()}|{offset}\n".encode())
    scale = len(points) * MICRO
    return {
        "issues": len(points), "adjusted_issues": updated,
        "base_MAE_K": Fraction(base_abs, scale), "corrected_MAE_K": Fraction(corrected_abs, scale),
        "delta_MAE_K": Fraction(corrected_abs - base_abs, scale),
        "base_bias_K": Fraction(base_signed, scale), "corrected_bias_K": Fraction(corrected_signed, scale),
        "paired_utc_days": {"wins": sum(v < 0 for v in days.values()),
                            "losses": sum(v > 0 for v in days.values()),
                            "ties": sum(v == 0 for v in days.values())},
        "correction_tape_sha256": tape.hexdigest(),
    }
