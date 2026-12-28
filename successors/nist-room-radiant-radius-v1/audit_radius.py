"""Validate the radius witness, count minimum and both exclusion proofs."""

import argparse
from hashlib import sha256

from run_radius import admit, bind, encode, need, recorded
from audit_robust import check_exclusion, endpoint_series, independent_budgets, requests, slack, statistics, witness


def validate_decision(result, times, gains, required, hours, vectors, cap, *, score):
    nodes = result["nodes"]
    need(type(nodes) is int and 1 <= nodes <= cap, "registered finite node limit")
    status = result["status"]
    if status == "feasible":
        chosen = witness(result["extra_issues"], set(times), hours)
        by_time = dict(zip(times, gains, strict=True))
        achieved = [sum(by_time[t][i] for t in chosen) for i in range(len(required))]
        slack_values = score(chosen)
        need(achieved == result["attained_gain"] and min(slack_values) >= 0
             and all(a >= b for a, b in zip(achieved, required, strict=True)),
             "literal witness satisfies all limits")
        return {"extra_reads": len(chosen), "slack": slack_values}
    if status == "excluded":
        proof = result["exclusion_tree"]
        need(len(proof) == nodes, "complete retained exclusion")
        return {"excluded_leaves": check_exclusion(proof, times, gains, required, hours, vectors)}
    need(status == "unresolved" and nodes == cap, "retained node exhaustion")
    return {"unresolved": True}


def audit(plan, model, margins, tree, accepted, prior, study, pin):
    year, phase = plan["calendar"].split("/")
    rows, calendars, _, _ = model.period(year)
    issue_pin = sha256(encode([t.isoformat() for t in rows])).hexdigest()
    hours = plan["spacing_h"]
    high = plan["excluded_radius_uK"]
    radius = high - 1
    need(study["study"] == plan["study"] and study["freeze_sha256"] == pin
         and study["calendar"] == plan["calendar"] and study["spacing_h"] == hours
         and study["issue_sha256"] == accepted["issue_sha256"] == prior["issue_sha256"] == issue_pin
         and study["radius_probe_uK"] == radius, "same frozen calendar, spacing and radius")
    baseline = set(requests(calendars[int(phase)], model.tapes[year], tree))
    _, stressed = endpoint_series(model, year, rows)
    hourly = {room: statistics([e[1][i] for e in rows.values()]) for i, room in enumerate(model.rooms)}
    vectors = [tuple(w) for w in accepted["weights"]]
    above = [t for t in prior["search"]["trials"] if t["radius_uK"] == high]
    need(len(above) == 1 and above[0]["decision"]["status"] == "excluded", "inherited strict radius exclusion")
    upper_times, upper_gains, upper_needed = independent_budgets(stressed(high), baseline, model.rooms, hourly, margins)
    upper_proof = above[0]["decision"]["exclusion_tree"]
    need(upper_needed == above[0]["required_gain"] and len(upper_proof) == above[0]["decision"]["nodes"],
         "inherited proof matches literal upper costs")
    upper_leaves = check_exclusion(upper_proof, upper_times, upper_gains, upper_needed, hours, vectors)

    panel = stressed(radius)
    times, gains, needed = independent_budgets(panel, baseline, model.rooms, hourly, margins)
    need(study["required_gain"] == needed, "literal costs at candidate radius")

    def score(chosen):
        return slack(panel, baseline.union(chosen), model.rooms, hourly, margins)

    decision = study["radius_decision"]
    node_limit = plan["maximum_search_nodes_per_trial"]
    verdict = validate_decision(decision, times, gains, needed, hours, vectors, node_limit, score=score)
    bounds = [prior["search"]["passes_uK"], radius - (decision["status"] == "excluded")]
    result = {"status": "PASS", "scored_issues": len(rows), "candidate_issues": len(times),
              "inherited_radius_excluded_leaves": upper_leaves, "probe": verdict}
    count = study["count_search"]
    if decision["status"] == "feasible":
        bounds[0] = radius
        count_vectors = [w + (0,) for w in vectors]
        count_vectors += [(*plan["count_weight_reference"], penalty) for penalty in plan["count_penalties"]]
        count_vectors.append((0, 0, 0, 0, 1))
        count_gains = [v + (-1,) for v in gains]
        attempts = count["trials"]
        trials_limit = plan["maximum_count_trials"]
        need(len(attempts) <= trials_limit, "registered count trial limit")
        lower, best = 0, verdict
        terminal = False
        evidence = []
        for record in attempts:
            cap = record["cap"]
            need(not terminal and cap >= 0 and cap == best["extra_reads"] - 1, "next tighter count cap")
            answer = validate_decision(record["decision"], times, count_gains, [*needed, -cap],
                                       hours, count_vectors, node_limit, score=score)
            if "extra_reads" in answer:
                best = answer
            else:
                terminal = True
                if "excluded_leaves" in answer:
                    lower = cap + 1
            evidence.append({"cap": cap, **answer})
        upper = best["extra_reads"]
        need((terminal or upper == 0 or len(attempts) == trials_limit)
             and count["minimum_count_bounds"] == [lower, upper], "authenticated count bounds")
        result |= {"best_witness": best, "count_certificates": evidence}
    else:
        need(count is None, "count requires a feasible radius witness")
    need(study["radius_bounds_uK"] == bounds, "authenticated integer radius bounds")
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--freeze-sha256", required=True)
    parser.add_argument("--study-sha256", required=True)
    args = parser.parse_args()
    *bound, freeze = bind()
    marker = admit(freeze, args.freeze_sha256)
    study = recorded(marker, args.study_sha256)
    report = audit(*bound, study, args.freeze_sha256)
    print(encode(report | {"study_sha256": args.study_sha256}).decode(), end="")
