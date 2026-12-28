"""Certify a maximum number of robust reversals under one NREL weather mix."""

import argparse
from collections import Counter
from fractions import Fraction as Q
from itertools import accumulate, pairwise
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
PARENT = HERE.with_name("nrel-auxiliary-weather-radius-v1")
RECEIPT = OWNER / "docs/results/2026/12-03/nrel-auxiliary-weather-radius-verification.json"
FREEZE = HERE / "freeze.json"
OUT = HERE / "results"

sys.path.insert(0, str(PARENT))
import run_radius as prior
from run_radius import claim, digest, emit, need, read


def bind():
    plan = read(HERE / "protocol.json")
    receipt = read(RECEIPT)
    pin = plan["radius_receipt_sha256"]
    need(pin == digest(RECEIPT) and receipt["exact_replay"] and
         receipt["status"] == receipt["independent_audit"]["status"] == "PASS", "verified pairwise weather radii")
    sources = receipt["files_sha256"] | {str(RECEIPT.relative_to(OWNER)): pin}
    for path, expected in sources.items():
        src = OWNER / path
        need(src.resolve() == src and src.is_relative_to(OWNER) and digest(src) == expected, "confined verified input")
    (_, weather, rest, base), old = prior.bind()
    before = PARENT / "results/study.json"
    need(digest(before) == receipt["study_sha256"] and digest(prior.FREEZE) == receipt["freeze_sha256"]
         and read(prior.FREEZE) == old, "same frozen radius matrix")
    files = ("protocol.json", "README.md", "run_joint.py", "audit_joint.py")
    freeze = {"study": plan["study"], "source_sha256": sources,
              "files_sha256": {name: digest(HERE / name) for name in files}}
    return plan, weather, rest, base, read(before), freeze


def simplex(rows, limits, objective):
    """Solve a small bounded max problem whose origin is feasible."""
    m, n = len(rows), len(objective)
    need(all(b >= 0 for b in limits), "feasible slack basis")
    table = [[*map(Q, a), *(Q(i == j) for j in range(m)), Q(b)]
             for i, (a, b) in enumerate(zip(rows, limits, strict=True))]
    reduced = [-Q(x) for x in objective] + [Q(0)] * (m + 1)
    basis = list(range(n, n + m))
    for _ in range(4096):
        enter = next((j for j, value in enumerate(reduced[:-1]) if value < 0), None)
        if enter is None:
            answer = [Q(0)] * n
            for idx, row in zip(basis, table, strict=True):
                if idx < n:
                    answer[idx] = row[-1]
            return answer, reduced[n:-1]
        feasible = [(row[-1] / row[enter], basis[i], i) for i, row in enumerate(table) if row[enter] > 0]
        need(feasible, "bounded weather-margin objective")
        _, _, depart = min(feasible)
        pivot = [x / table[depart][enter] for x in table[depart]]
        table[depart] = pivot
        for i, row in enumerate(table):
            if i != depart and row[enter]:
                factor = row[enter]
                table[i] = [x - factor*y for x, y in zip(row, pivot, strict=True)]
        reduced = [x - reduced[enter]*y for x, y in zip(reduced, pivot, strict=True)]
        basis[depart] = enter
    raise ValueError("weather-margin pivot budget exhausted")


def subset_certificate(curves, positions, budget):
    n = len(positions)
    mass = Q(1, n)
    gaps = [b-a for a, b in pairwise(positions)]
    local = [sum(e)*mass for e in curves]
    shift = max(local) + 1
    # Nonnegative bin weights constrain adjacent prefix deviations.
    steps = [[int(j == i-1) - int(j == i) for j in range(n-1)] for i in range(n)]
    rows = [step + [-s for s in step] + [0] for step in steps]
    rows.append(gaps + gaps + [0])
    for curve in curves:
        contrast = [a-b for a, b in pairwise(curve)]
        rows.append(contrast + [-x for x in contrast] + [1])
    values, dual = simplex(rows, [mass]*n + [budget] + [shift-a for a in local], [0]*(2*n-2) + [1])
    u = [Q(0), *(a-b for a, b in zip(values[:n-1], values[n-1:-1], strict=True)), Q(0)]
    weights = [mass + b-a for a, b in pairwise(u)]
    displacement = sum(g*abs(x) for g, x in zip(gaps, u[1:-1], strict=True))
    price, coefficients = dual[n], dual[n+1:]
    maximum = max(sum(a*b for a, b in zip(weights, curve, strict=True)) for curve in curves)
    need(sum(weights) == 1 and min(weights) >= 0 and displacement <= budget and sum(coefficients) == 1
         and values[-1] == shift-maximum, "attaining common mixture and supported maximum")
    return {"minimum_maximum_adverse_contrast": maximum, "heating_weights": weights, "transport_F": displacement,
            "transport_price": price, "contrast_weights": coefficients}


def effects(base, radius):
    labels = radius["matched_bins_F"]
    curves = {}
    for card in radius["pairs"]:
        a, b = card["sites"]
        hi, lo = (a, b) if card["equal_bin_sign"] > 0 else (b, a)
        rows = []
        for mode in base["rounding_models"].values():
            first, second = [mode["sites"][str(i)]["numeric_bins"] for i in (hi, lo)]
            rows.append(tuple(Q(first[k][3])-Q(second[k][2]) for k in labels))
        need(rows[0] == rows[1] and sum(rows[0]) > 0, "same adverse contrast under both rounding models")
        curves[a, b] = rows[0]
    return curves


def build(plan, weather, rest, base, radius, marker):
    positions = list(map(Q, radius["centres_F"]))
    curves = effects(base, radius)
    cases = {}
    for label in plan["budgets_F"]:
        budget = Q(label)
        candidates = [card["sites"] for card in radius["pairs"]
                      if (tie := card["first_rounding_robust_tie"])["strict_reverse_possible"]
                      and Q(tie["radius_F"]) < budget]
        need(len(candidates) == radius["summary_by_budget_F"][label]["strict_reversal_under_all_rounding"],
             "all individually possible reversals retained")
        subsets = {}
        for mask in range(1, 1 << len(candidates)):
            chosen = [curves[tuple(pair)] for i, pair in enumerate(candidates) if mask & (1 << i)]
            subsets[str(mask)] = subset_certificate(chosen, positions, budget)
        feasible = Counter(int(k).bit_count() for k, c in subsets.items() if c["minimum_maximum_adverse_contrast"] < 0)
        largest = max(feasible, default=0)
        masks = [int(k) for k, c in subsets.items() if int(k).bit_count() == largest and c["minimum_maximum_adverse_contrast"] < 0]
        best = min(masks, key=lambda k: (subsets[str(k)]["minimum_maximum_adverse_contrast"], k), default=None)
        cases[label] = {"candidate_pairs": candidates, "subsets": subsets,
                        "feasible_subsets_by_size": dict(feasible), "maximum_simultaneous_reversals": largest,
                        "maximum_subset_masks": masks, "best_maximum_subset_mask": best}
    return marker | {"centres_F": positions, "audited_pair_count": len(curves), "cases": cases}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action", choices=("seal", "capture", "replay", "audit"))
    cli.add_argument("--freeze-sha256")
    cli.add_argument("--study-sha256")
    args = cli.parse_args()
    *inputs, method = bind()
    if args.action == "seal":
        need(not OUT.exists(), "fresh joint weather study")
        claim(FREEZE, method)
        print(digest(FREEZE))
        return
    need(read(FREEZE) == method and digest(FREEZE) == args.freeze_sha256, "pinned joint weather freeze")
    marker = {"study": method["study"], "freeze_sha256": args.freeze_sha256}
    first, study = OUT / "first-attempt.json", OUT / "study.json"
    if args.action == "capture":
        OUT.mkdir()
        claim(first, marker)
        claim(study, build(*inputs, marker))
        print(digest(study))
        return
    need(read(first) == marker and digest(study) == args.study_sha256, "pinned joint weather outcome")
    if args.action == "replay":
        need(study.read_bytes() == emit(build(*inputs, marker)), "byte-identical joint weather replay")
        print(args.study_sha256)
    else:
        from audit_joint import audit
        sys.stdout.buffer.write(emit(audit(*inputs, read(study), marker) | {"study_sha256": args.study_sha256}))


if __name__ == "__main__":
    main()
