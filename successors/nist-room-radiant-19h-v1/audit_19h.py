"""Check a witness or all branches of the joint 19 h certificate."""

import argparse
from bisect import bisect_right
from datetime import datetime, timedelta
from fractions import Fraction
from hashlib import sha256
from itertools import pairwise

from run_19h import admit, bind, encode, need, recorded
from audit_spacing import independent_budgets
from audit_topup import score, statistics
from risk_policy import requests


def takes(times, hours):
    frontier, endpoint = [], 0
    for i, t in enumerate(times):
        endpoint = max(endpoint, i + 1)
        while endpoint < len(times) and times[endpoint] - t < timedelta(hours=hours):
            endpoint += 1
        frontier.append(endpoint)
    return frontier


def reversed_prefix(times, gains, hours, weight):
    # Reverse elapsed time and solve the same resource constraint by prefixes.
    shifts = [times[-1] - t for t in reversed(times)]
    end_before = timedelta(hours=hours)
    table = [{0: 0}]
    for i, (time, gains_i) in enumerate(zip(shifts, reversed(gains), strict=True)):
        prefix = bisect_right(shifts, time - end_before, 0, i)
        updated = dict(table[-1])
        change = sum(a * b for a, b in zip(weight, gains_i, strict=True))
        for removed, amount in table[prefix].items():
            k = removed + gains_i[1]
            next_score = amount + change
            updated[k] = max(updated.get(k, next_score), next_score)
        table.append(updated)
    return table[::-1]


def check_exclusion(tree, times, gains, needed, hours, vectors):
    use_next = takes(times, hours)
    tables = {}
    branches = [(0, needed)]
    leaves = 0
    for code in tree:
        need(branches and type(code) is int and 0 <= code <= len(vectors), "valid complete branch traversal")
        index, remaining = branches.pop()
        if code:
            weight = vectors[code - 1]
            if weight not in tables:
                tables[weight] = reversed_prefix(times, gains, hours, weight)
            attainable = tables[weight][index]
            limit = max((v for k, v in attainable.items() if k >= remaining[1]), default=None)
            target = sum(a * b for a, b in zip(weight, remaining, strict=True))
            need(limit is None or limit < target, "strict bound on every remaining continuation")
            leaves += 1
        else:
            need(index < len(times), "nonterminal two-way branch")
            branches.append((index + 1, remaining))
            reduced = [a - b for a, b in zip(remaining, gains[index], strict=True)]
            branches.append((use_next[index], reduced))
    need(not branches and leaves > 0, "complete two-way exclusion proof")
    return leaves


def audit(plan, model, margins, tree, panel, prior, study, pin):
    year, phase = plan["calendar"].split("/")
    rows, calendars, _, _ = model.period(year)
    hourly = {r: statistics([e[1][i] for e in rows.values()]) for i, r in enumerate(model.rooms)}
    baseline = list(requests(calendars[int(phase)], model.tapes[year], tree))
    times, gains, needed = independent_budgets(rows, baseline, model.rooms, hourly, margins)
    issue_pin = sha256(encode([t.isoformat() for t in rows])).hexdigest()
    h = plan["spacing_h"]
    need(study["study"] == plan["study"] and study["freeze_sha256"] == pin and study["spacing_h"] == h
         and study["calendar"] == plan["calendar"] and study["issue_sha256"] == issue_pin == panel["issue_sha256"]
         and study["required_gain"] == needed == panel["required_gain"], "same independently rebuilt schedule")
    trials = prior["records"][str(h)]["trials"]
    ranked = sorted(enumerate(trials), key=lambda z: (
        Fraction(z[1]["conditional_maximum"] - z[1]["target"], max(1, abs(z[1]["target"]))), z[0]))
    weights = [tuple(x["weights"]) for _, x in ranked[:plan["tight_parent_weights"]]]
    vectors = list(dict.fromkeys(weights + [(1, 0, 0, 0), (0, 0, 1, 0), (0, 0, 0, 1)]))
    need(study["weights"] == [list(w) for w in vectors], "frozen parent support weight ranking")
    decision = study["decision"]
    status = decision["status"]
    nodes = decision["nodes"]
    need(type(nodes) is int and 1 <= nodes <= plan["maximum_search_nodes"], "registered finite branch budget")
    result = {"status": "PASS", "decision": status, "nodes": nodes, "candidate_issues": len(times)}
    endpoints = [h - 1, h + 1]
    if status == "feasible":
        selected = [datetime.fromisoformat(t) for t in decision["extra_issues"]]
        need(selected == sorted(set(selected)) and set(selected) <= set(times)
             and all(b - a >= timedelta(hours=h) for a, b in pairwise(selected)), "valid literal 19 h witness")
        by_time = dict(zip(times, gains, strict=True))
        achieved = [sum(by_time[t][j] for t in selected) for j in range(len(needed))]
        metrics = score(rows, sorted([*baseline, *selected]), model.rooms, hourly, margins)
        need(achieved == decision["attained_gain"] and all(a >= b for a, b in zip(achieved, needed, strict=True))
             and all(metrics["within_both_limits"].values()), "witness meets all four original limits")
        endpoints[0] = h
        result |= {"extra_requests": len(selected), "penalty_K": metrics["penalty_K"]}
    elif status == "excluded":
        proof = decision["exclusion_tree"]
        need(len(proof) == nodes, "full retained branch evidence")
        result["certified_leaf_exclusions"] = check_exclusion(proof, times, gains, needed, h, vectors)
        endpoints[1] = h
    else:
        need(status == "unresolved" and nodes == plan["maximum_search_nodes"], "retained budget exhaustion")
    need(study["spacing_bracket_h"] == endpoints, "correct final spacing interval")
    return result | {"spacing_bracket_h": endpoints}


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
