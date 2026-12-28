"""Find exact temperature-mixture transport radii for NREL site pairs."""

import argparse
from collections import Counter
from fractions import Fraction as Q
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
PRIOR = HERE.with_name("nrel-auxiliary-weather-v1")
RECEIPT = OWNER / "docs/results/2026/12-02/nrel-auxiliary-weather-verification.json"
FREEZE = HERE / "freeze.json"
OUT = HERE / "results"

sys.path.insert(0, str(PRIOR))
import run_weather as parent
from run_weather import claim, digest, emit, need, read


def bind():
    plan = read(HERE / "protocol.json")
    pin = plan["parent_receipt_sha256"]
    proof = read(RECEIPT)
    need(pin == digest(RECEIPT) and proof["status"] == proof["independent_audit"]["status"] == "PASS"
         and proof["exact_replay"], "pinned weather standardization evidence")
    for path, digest_value in proof["files_sha256"].items():
        source = OWNER / path
        need(source.resolve() == source and source.is_relative_to(OWNER) and digest(source) == digest_value,
             f"pinned input {path}")
    previous, prior, method = parent.bind()
    result = PRIOR / "results/study.json"
    observed = read(result)
    need(digest(result) == proof["study_sha256"] and observed["freeze_sha256"] == proof["freeze_sha256"]
         and read(PRIOR / "freeze.json") == method, "same first weather study")
    freeze = {"study": plan["study"], "parent_receipt_sha256": pin,
              "files_sha256": {name: digest(HERE / name) for name in ("README.md", "protocol.json", "run_radius.py", "audit_radius.py")}}
    return (plan, previous, prior, observed), freeze


def edges(positions, effects, origin):
    by_cost = {}
    for j, at in enumerate(positions):
        cost = abs(at-positions[origin])
        benefit = effects[origin]-effects[j]
        by_cost[cost] = max(by_cost.get(cost, (benefit, -j)), (benefit, -j))
    hull = []
    for cost, (benefit, j) in sorted(by_cost.items()):
        if hull and benefit <= hull[-1][1]:
            continue
        while len(hull) >= 2:
            a, b = hull[-2:]
            if (b[1]-a[1])*(cost-b[0]) > (benefit-b[1])*(b[0]-a[0]):
                break
            hull.pop()
        hull.append((cost, benefit, -j))
    return hull


def tie(positions, effects):
    if min(effects) > 0:
        return {"radius_F": None, "strict_reverse_possible": False}
    mass = Q(1, len(positions))
    needed = sum(effects)*mass
    need(needed > 0, "strict order under the reference mixture")
    segments = []
    for i in range(len(positions)):
        hull = edges(positions, effects, i)
        for a, b in zip(hull, hull[1:]):
            marginal_cost = (b[0]-a[0])/(b[1]-a[1])
            segments.append((marginal_cost, i, a, b))
    moves = [[(i, mass)] for i in range(len(positions))]
    total = Q(0)
    for price, i, before, after in sorted(segments):
        capacity = (after[1]-before[1])*mass
        supplied = min(needed, capacity)
        share = supplied/(after[1]-before[1])
        need(moves[i] == [(before[2], mass)], "origin segments allocated in marginal order")
        moves[i] = [(dest, q) for dest, q in ((before[2], mass-share), (after[2], share)) if q]
        total += supplied*price
        needed -= supplied
        if needed == 0:
            arcs = [[i, j, str(q)] for i, destinations in enumerate(moves) for j, q in destinations]
            return {"radius_F": str(total), "strict_reverse_possible": min(effects) < 0,
                    "shadow_cost_F_per_fraction": str(price), "tie_arcs": arcs}
    raise ValueError("a nonpositive bin must allow a tie")


def summarize(rows, budgets):
    result = {}
    for text in budgets:
        budget = Q(text)
        counts = Counter()
        for row in rows:
            lower, upper = row["first_possible_tie"], row["first_rounding_robust_tie"]
            lo, hi = lower["radius_F"], upper["radius_F"]
            counts["original_order_guaranteed"] += lo is None or budget < Q(lo)
            counts["strict_reversal_possible"] += lower["strict_reverse_possible"] and budget > Q(lo)
            counts["strict_reversal_under_all_rounding"] += upper["strict_reverse_possible"] and budget > Q(hi)
        result[text] = counts
    return result


def evaluate(plan, previous, prior, observed, marker):
    labels = previous["common_bins_F"]
    centres = [sum(map(Q, label.split("_")))/2 for label in labels]
    modes = observed["rounding_models"]
    baseline = modes["as_printed"]
    rows = []
    for reference in baseline["pairs"]:
        a, b = map(str, reference["sites"])
        effects_by_model = []
        for mode in modes.values():
            first, second = (mode["sites"][k]["numeric_bins"] for k in (a, b))
            effects_by_model.append([parent.difference(tuple(map(Q, first[label][2:])), tuple(map(Q, second[label][2:])))
                                     for label in labels])
        effects = effects_by_model[0]
        need(all(effects == row for row in effects_by_model[1:]), "same attainable percentages in both hour-rounding models")
        sign = parent.relation(tuple(map(Q, reference["equal_bin_difference"])))
        need(sign != 0, "strict equal-weight ordering across display rounding")
        oriented = [sorted(sign*x for x in band) for band in effects]
        lower, upper = zip(*oriented, strict=True)
        early, late = tie(centres, lower), tie(centres, upper)
        if late["radius_F"] is not None:
            need(early["radius_F"] is not None and Q(early["radius_F"]) <= Q(late["radius_F"]), "nested reversal radii")
        rows.append({"sites": reference["sites"], "equal_bin_sign": sign,
                     "site_specific_order_reversed_at_equal_bins": reference["equal_bin_reversal"],
                     "first_possible_tie": early, "first_rounding_robust_tie": late})
    need(len(rows) == 55, "complete all-electric pair roster")
    return marker | {"matched_bins_F": labels, "centres_F": list(map(str, centres)), "pair_count": len(rows),
                     "source_rounding_models": sorted(modes), "pairs": rows,
                     "summary_by_budget_F": summarize(rows, plan["transport_budget_F"])}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action", choices=("seal", "capture", "replay", "audit"))
    cli.add_argument("--freeze-sha256")
    cli.add_argument("--study-sha256")
    args = cli.parse_args()
    inputs, method = bind()
    if args.action == "seal":
        need(not OUT.exists(), "fresh weather radius study")
        claim(FREEZE, method)
        print(digest(FREEZE))
        return
    need(digest(FREEZE) == args.freeze_sha256 and read(FREEZE) == method, "pinned weather radius method")
    marker = {"study": method["study"], "freeze_sha256": args.freeze_sha256}
    first, result = OUT / "first-attempt.json", OUT / "study.json"
    if args.action == "capture":
        OUT.mkdir()
        claim(first, marker)
        claim(result, evaluate(*inputs, marker))
        print(digest(result))
        return
    need(read(first) == marker and digest(result) == args.study_sha256, "pinned first weather radius outcome")
    if args.action == "replay":
        need(result.read_bytes() == emit(evaluate(*inputs, marker)), "byte-identical weather radius replay")
        print(args.study_sha256)
    else:
        from audit_radius import audit
        proof = audit(*inputs, read(result), marker)
        sys.stdout.buffer.write(emit(proof | marker | {"study_sha256": args.study_sha256}))


if __name__ == "__main__":
    main()
