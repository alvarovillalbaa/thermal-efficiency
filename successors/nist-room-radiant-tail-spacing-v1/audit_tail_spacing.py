"""Verify conditional bounds in reverse time and rescore the witness."""

import argparse
from bisect import bisect_left
from datetime import datetime, timedelta
from hashlib import sha256
from itertools import pairwise

from run_tail_spacing import admit, bind, encode, need, recorded
from audit_spacing import independent_budgets
from audit_topup import score, statistics
from risk_policy import requests


def suffix_gain(times, gains, gap, weights, tail_axis, target):
    table = [{} for _ in times] + [{0: 0}]
    for i in reversed(range(len(times))):
        next_i = bisect_left(times, times[i] + gap, i + 1)
        values = table[i + 1].copy()
        reward = sum(g * w for g, w in zip(gains[i], weights, strict=True))
        for k, basis in table[next_i].items():
            total = k + gains[i][tail_axis]
            together = basis + reward
            if total not in values or values[total] < together:
                values[total] = together
        table[i] = values
    return max((v for k, v in table[0].items() if k >= target), default=None)


def audit(plan, model, margins, tree, panel, result, pin):
    year, phase = plan["calendar"].split("/")
    rows, calendars, _, _ = model.period(year)
    hourly = {r: statistics([p[1][i] for p in rows.values()]) for i, r in enumerate(model.rooms)}
    baseline = list(requests(calendars[int(phase)], model.tapes[year], tree))
    times, gains, needed = independent_budgets(rows, baseline, model.rooms, hourly, margins)
    issue_hash = sha256(encode([t.isoformat() for t in rows])).hexdigest()
    need(result["study"] == plan["study"] and result["freeze_sha256"] == pin and result["calendar"] == plan["calendar"]
         and result["issue_sha256"] == issue_hash == panel["issue_sha256"]
         and result["required_gain"] == needed == panel["required_gain"], "same archive and error limits")
    allowed = list(dict.fromkeys([(0, 0, 0, 1), *((a, 0, b, w) for a, b in plan["mae_weight_pairs"]
                                                for w in plan["bedroom_tail_weights_uK"])]))
    count = 0
    summaries = {}
    outcome = result["records"]
    axis = plan["hard_tail_axis"]
    need(set(outcome) == set(map(str, plan["elapsed_spacings_h"])), "both unresolved parent spacings")
    for h in plan["elapsed_spacings_h"]:
        card = outcome[str(h)]
        gap = timedelta(hours=h)
        trials = card["trials"]
        need(1 <= len(trials) <= len(allowed), "registered conditional trial budget")
        exclusions = []
        for card_trial, vector in zip(trials, allowed[:len(trials)], strict=True):
            expected = suffix_gain(times, gains, gap, vector, axis, needed[axis])
            required = sum(v * gain for v, gain in zip(vector, needed, strict=True))
            need(tuple(card_trial["weights"]) == vector and card_trial["conditional_maximum"] == expected
                 and card_trial["target"] == required, "independent conditional maximum")
            exclusions.append(expected is None or expected < required)
            count += 1
        status = card["status"]
        summary = {"status": status}
        if status == "feasible":
            chosen = [datetime.fromisoformat(t) for t in card["extra_issues"]]
            need(chosen == sorted(set(chosen)) and set(chosen) <= set(times)
                 and all(b - a >= gap for a, b in pairwise(chosen)), "valid witness spacing")
            available = dict(zip(times, gains, strict=True))
            totals = [sum(available[t][i] for t in chosen) for i in range(len(needed))]
            last = trials[-1]
            need(totals == card["attained_gain"] and all(a >= b for a, b in zip(totals, needed, strict=True))
                 and sum(v * x for v, x in zip(last["weights"], totals, strict=True)) == last["conditional_maximum"]
                 and not any(exclusions), "joint attainment of all four budgets")
            witness = score(rows, sorted([*baseline, *chosen]), model.rooms, hourly, margins)
            need(all(witness["within_both_limits"].values()), "all original archived room limits")
            summary.update(extras=len(chosen), penalty_K=witness["penalty_K"])
        elif status == "excluded":
            need(exclusions[-1] and not any(exclusions[:-1]), "strict conditional impossibility")
        else:
            need(status == "unresolved" and len(trials) == len(allowed) and not any(exclusions),
                 "retained conditional optimization gap")
        summaries[str(h)] = summary
    lo = max([panel["largest_feasible_h"], *(int(g) for g, row in summaries.items() if row["status"] == "feasible")])
    hi = min([panel["first_excluded_h"], *(int(g) for g, row in summaries.items() if row["status"] == "excluded")])
    need(result["spacing_bracket_h"] == [lo, hi] and lo < hi
         and result["exact_integer_maximum"] is (lo + 1 == hi), "valid spacing boundary combination")
    return {"status": "PASS", "calendar": plan["calendar"], "candidate_issues": len(times),
            "confirmed_conditional_maxima": count, "case_summaries": summaries, "spacing_bracket_h": [lo, hi]}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--freeze-sha256", required=True)
    parser.add_argument("--study-sha256", required=True)
    args = parser.parse_args()
    *inputs, freeze = bind()
    marker = admit(freeze, args.freeze_sha256)
    study = recorded(marker, args.study_sha256)
    result = audit(*inputs, study, args.freeze_sha256)
    print(encode(result | {"study_sha256": args.study_sha256}).decode(), end="")
