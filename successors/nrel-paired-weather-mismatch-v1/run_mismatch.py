"""Find exact paired-weather radii with pooled and same-mean constraints."""

import argparse
from collections import Counter
from fractions import Fraction as Q
from itertools import accumulate, pairwise, product
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
PRIOR = HERE.with_name("nrel-auxiliary-weather-radius-v1")
RECEIPT = OWNER / "docs/results/2026/12-03/nrel-auxiliary-weather-radius-verification.json"
FREEZE = HERE / "freeze.json"
OUT = HERE / "results"

sys.path.insert(0,str(PRIOR))
import run_radius as radius
from run_radius import claim, digest, emit, need, read


def bind():
    plan = read(HERE/"protocol.json")
    pin = plan["shared_weather_receipt_sha256"]
    proof = read(RECEIPT)
    need(pin == digest(RECEIPT) and proof["status"] == proof["independent_audit"]["status"] == "PASS"
         and proof["exact_replay"], "pinned shared weather comparison")
    files = proof["files_sha256"] | {str(RECEIPT.relative_to(OWNER)): pin}
    for path, expected in files.items():
        src = OWNER/path
        need(src.is_relative_to(OWNER) and src.resolve() == src and digest(src) == expected, "confined pinned table and proofs")
    (_, weather, rest, base), old = radius.bind()
    result = PRIOR/"results/study.json"
    need(read(PRIOR/"freeze.json") == old and digest(PRIOR/"freeze.json") == proof["freeze_sha256"]
         and digest(result) == proof["study_sha256"], "pinned original weather radii")
    names = ("protocol.json", "README.md", "run_mismatch.py", "audit_mismatch.py", "verify_export.py")
    method = {"study": plan["study"], "source_sha256": files, "files_sha256": {n:digest(HERE/n) for n in names}}
    return plan, weather, rest, base, read(result), method


def mix(left, right, w):
    return tuple(a+w*(b-a) for a,b in zip(left,right,strict=True))


def census(gaps):
    n = len(gaps)+1
    all_paths = {tuple(accumulate(steps))[:-1] for steps in product((-1,0,1),repeat=n) if sum(steps) == 0}

    def mean(path):
        return sum(a*b for a,b in zip(path,gaps,strict=True))

    equal_mean = {p for p in all_paths if mean(p) == 0}
    for orthant in product((-1,1),repeat=n-1):
        negative, positive = [],[]
        for path in all_paths:
            if all(a*b >= 0 for a,b in zip(orthant,path,strict=True)):
                m = mean(path)
                if m < 0:
                    negative.append((path,m))
                elif m > 0:
                    positive.append((path,m))
        for (p,a),(q,b) in product(negative,positive):
            equal_mean.add(mix(p,q,-a/(b-a)))
    return {"pooled_uniform": sorted(all_paths), "pooled_uniform_equal_mean": sorted(equal_mean)}


def cost(path, gaps):
    return sum(abs(x)*gap for x,gap in zip(path,gaps,strict=True))/(len(gaps)+1)


def extremum(gaps, points, first, second):
    n = len(first)
    base = (sum(first)-sum(second))/n
    coefficients = tuple((a+c-b-d)/n for (a,b),(c,d) in zip(pairwise(first),pairwise(second),strict=True))

    def disparity(path):
        return base+sum(f*c for f,c in zip(path,coefficients,strict=True))

    need(base > 0, "strict archived equal-bin order")
    by_contrast = {}
    for path, moved in points:
        x = disparity(path)
        by_contrast[x] = min(by_contrast.get(x,(moved,path)),(moved,path))
    lo = min(by_contrast)
    row = {"minimum_contrast": str(lo), "minimum_contrast_path": list(map(str,by_contrast[lo][1])),
           "strict_reverse_possible": lo < 0}
    if lo > 0:
        return row | {"radius_F": None}
    hull = []
    for x,(y,path) in sorted(by_contrast.items()):
        while len(hull) >= 2:
            a,b = hull[-2:]
            if (b[1]-a[1])*(x-b[0]) < (y-b[1])*(b[0]-a[0]):
                break
            hull.pop()
        hull.append((x,y,path))
    a,b = next((a,b) for a,b in pairwise(hull) if a[0] <= 0 < b[0])
    share = -a[0]/(b[0]-a[0])
    tied = mix(a[2],b[2],share)
    y = a[1]+share*(b[1]-a[1])
    need(disparity(tied) == 0 and cost(tied,gaps) == y, "attaining paired tie")
    multiplier = (a[1]-b[1])/(b[0]-a[0])
    need(y > 0 and multiplier > 0, "supporting line has positive cost and shadow price")
    return row | {"radius_F": str(y), "tie_path": list(map(str,tied)), "shadow_cost_F_per_fraction": str(multiplier)}


def summarize(rows, variants, budgets):
    result = {}
    for arm in variants:
        out = result[arm] = {}
        for label in budgets:
            limit = Q(label)
            counts = Counter()
            for row in rows:
                low,high = (row["arms"][arm][k] for k in ("possible","rounding_robust"))
                a,b = (None if x["radius_F"] is None else Q(x["radius_F"]) for x in (low,high))
                counts["original_order_guaranteed"] += a is None or limit < a
                counts["strict_reversal_possible"] += low["strict_reverse_possible"] and limit > a
                counts["strict_reversal_under_all_rounding"] += high["strict_reverse_possible"] and limit > b
            out[label] = counts
    return result


def evaluate(plan, weather, rest, base, previous, marker):
    labels = weather["common_bins_F"]
    centres = [sum(map(Q,b.split("_")))/2 for b in labels]
    gaps = [b-a for a,b in pairwise(centres)]
    geometry = {k:[(path,cost(path,gaps)) for path in paths] for k,paths in census(gaps).items()}
    need(len(centres) == 6 and list(geometry) == plan["arms"], "registered domain")
    modes = base["rounding_models"]
    rows = []
    for reference in previous["pairs"]:
        site_order = reference["sites"] if reference["equal_bin_sign"] > 0 else list(reversed(reference["sites"]))
        ranges = []
        for mode in modes.values():
            ranges.append([[tuple(map(Q,mode["sites"][str(site)]["numeric_bins"][b][2:])) for b in labels] for site in site_order])
        need(all(r == ranges[0] for r in ranges), "same display endpoints under both hour-rounding models")
        high,low = ranges[0]
        result = {}
        for arm,points in geometry.items():
            result[arm] = {"possible": extremum(gaps,points,[x[0] for x in high],[x[1] for x in low]),
                           "rounding_robust": extremum(gaps,points,[x[1] for x in high],[x[0] for x in low])}
        rows.append({"sites": reference["sites"], "higher_runtime_at_uniform": site_order[0], "arms": result})
    need(len(rows) == 55, "complete verified pair roster")
    return marker | {"matched_bins_F":labels,"centres_F":list(map(str,centres)),"pairs":rows,
                     "shared_weather_summary_by_budget_F": previous["summary_by_budget_F"],
                     "summary_by_per_site_budget_F": summarize(rows,plan["arms"],plan["per_site_budget_F"])}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action",choices=("seal","capture","replay","audit"))
    cli.add_argument("--freeze-sha256")
    cli.add_argument("--study-sha256")
    args = cli.parse_args()
    *inputs, method = bind()
    if args.action == "seal":
        need(not OUT.exists(), "fresh paired mismatch study")
        claim(FREEZE,method)
        print(digest(FREEZE))
        return
    need(read(FREEZE) == method and digest(FREEZE) == args.freeze_sha256, "pinned paired mismatch method")
    marker = {"study":method["study"],"freeze_sha256":args.freeze_sha256}
    first,study = OUT/"first-attempt.json",OUT/"study.json"
    if args.action == "capture":
        OUT.mkdir()
        claim(first,marker)
        claim(study,evaluate(*inputs,marker))
        print(digest(study))
        return
    need(read(first) == marker and digest(study) == args.study_sha256, "pinned paired mismatch result")
    if args.action == "replay":
        need(study.read_bytes() == emit(evaluate(*inputs,marker)), "byte-identical paired mismatch replay")
        print(args.study_sha256)
    else:
        from audit_mismatch import audit
        sys.stdout.buffer.write(emit(audit(*inputs,read(study),marker) | {"study_sha256":args.study_sha256}))


if __name__ == "__main__":
    main()
