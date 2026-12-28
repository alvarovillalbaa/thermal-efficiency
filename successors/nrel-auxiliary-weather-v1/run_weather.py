"""Bound and standardize auxiliary heating runtime from the published bins."""

import argparse
from collections import Counter
import csv
from fractions import Fraction as Q
from itertools import combinations
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
PARENT = HERE.with_name("nrel-field-cop-boundary-v1")
RECEIPT = OWNER / "docs/results/2026/12-02/nrel-field-cop-boundary-verification.json"
FREEZE = HERE / "freeze.json"
OUT = HERE / "results"
FILES = ("README.md", "protocol.json", "table12-nrel.csv", "table12-doe.tsv", "run_weather.py", "audit_weather.py")

sys.path.insert(0, str(PARENT))
import run as previous
from run import claim, digest, emit, need, read


def bind():
    plan = read(HERE / "protocol.json")
    pin = plan["parent_receipt_sha256"]
    receipt = read(RECEIPT)
    need(pin == digest(RECEIPT) and receipt["status"] == receipt["independent_audit"]["status"] == "PASS"
         and receipt["exact_replay"], "pinned heating-boundary study")
    for path, expected in receipt["files_sha256"].items():
        src = OWNER / path
        need(src.resolve() == src and src.is_relative_to(OWNER) and digest(src) == expected, "confined pinned prior source")
    earlier, _, method = previous.bind()
    need(read(PARENT / "freeze.json") == method and digest(PARENT / "freeze.json") == receipt["freeze_sha256"]
         and digest(PARENT / "results/study.json") == receipt["study_sha256"], "unchanged site identity evidence")
    freeze = {"study": plan["study"], "parent_receipt_sha256": pin,
              "files_sha256": {name: digest(HERE / name) for name in FILES}}
    return plan, earlier, freeze


def load_table(plan, prior):
    with (HERE / "table12-nrel.csv").open(newline="") as file:
        data = csv.DictReader(file, strict=True)
        bins = plan["all_bins_F"]
        need(data.fieldnames == ["site", "total_hours", *bins], "same registered source columns")
        rows = {int(row["site"]): (row["total_hours"], {name: tuple(row[name].split("|")) for name in bins}) for row in data}
    need(list(rows) == prior["site_roster"], "same complete publisher site roster")
    return rows


def runtime_box(hours, share, rounding):
    # Hours use either literal precision or a fixed tenth-hour display.
    decimals = len(hours.split(".")[-1]) if "." in hours else 0
    error = Q(1, 20) if rounding == "tenths_for_all_aux_hours" else Q(1, 2*10**decimals)
    center, proportion = Q(hours), Q(share)/100
    return (max(Q(0), center-error), center+error,
            max(Q(0), proportion-Q(1, 2000)), min(Q(1), proportion+Q(1, 2000)))


def heating_limits(box, cap):
    a, b, p, q = box
    return a/q, min(cap, b/p) if p else cap


def profile(boxes, cap, target, side):
    position, segments = {}, []
    for name, box in boxes.items():
        a, b, p, q = box
        lo, hi = heating_limits(box, cap)
        need(lo <= hi, "in-bin runtime interval")
        position[name] = lo
        if side > 0:
            bend = min(hi, max(lo, a/p)) if p else hi
            rates = (-target, p-target)
        else:
            bend = min(hi, max(lo, b/q))
            rates = (target-q, target)
        for (start, end), slope in zip(((lo, bend), (bend, hi)), rates, strict=True):
            if end > start:
                segments.append((slope, name, start, end))
    balance = cap-sum(position.values())
    need(balance >= 0, "all matched bins can fit the available data hours")
    multiplier = Q(0)
    for slope, name, start, end in sorted(segments):
        if slope >= 0:
            break
        additional = min(balance, end-start)
        position[name] += additional
        balance -= additional
        if balance == 0:
            multiplier = -slope
            break
    pairs = {}
    for name, h in position.items():
        a, b, p, q = boxes[name]
        pairs[name] = (h, max(a, p*h) if side > 0 else min(b, q*h))
    return pairs, multiplier


def bound(boxes, cap, side):
    target = Q(0) if side > 0 else Q(1)
    tried = set()
    while target not in tried:
        tried.add(target)
        pairs, multiplier = profile(boxes, cap, target, side)
        h, a = map(sum, zip(*pairs.values(), strict=True))
        need(h > 0, "matched numeric bins contain positive heating support")
        if a/h == target:
            return {"ratio": str(target), "hours_cap_multiplier": str(multiplier),
                    "witness_h_and_a": {name: list(map(str, pair)) for name, pair in pairs.items()},
                    "fractional_steps": len(tried)}
        target = a/h
    raise ValueError("fractional optimization returned to an earlier ratio")


def difference(a, b):
    return a[0]-b[1], a[1]-b[0]


def relation(band):
    return -1 if band[1] < 0 else 1 if band[0] > 0 else 0


def evaluate(plan, prior, marker):
    table = load_table(plan, prior)
    matched = plan["common_bins_F"]
    dual = set(prior["missing_system_data_sites"])
    out = {}
    for rounding in plan["rounding_models"]:
        sites, cohorts = {}, {}
        for site, (total, printed) in table.items():
            by_bin = {name: runtime_box(h, p, rounding) for name, (h, p) in printed.items() if p != "NA"}
            cap = Q(total)+Q(1, 2)
            reserved = sum(box[0]/box[3] for name, box in by_bin.items() if name not in matched)
            low_share_hours = sum(a/p for a, _, p, _ in by_bin.values() if a)
            need(low_share_hours < cap, "least displayed shares can coexist within the total hours")
            selected = {name: by_bin[name] for name in matched}
            bands = [box[2:] for box in selected.values()]
            equal = tuple(sum(col)/len(bands) for col in zip(*bands, strict=True))
            bounds = [bound(selected, cap-reserved, side) for side in (1, -1)]
            observed = tuple(Q(item["ratio"]) for item in bounds)
            need(observed[0] <= observed[1], "ordered exposure-weighted fractions")
            sites[str(site)] = {"fuel": "dual_fuel" if site in dual else "all_electric", "total_data_upper_h": str(cap),
                                "unmatched_minimum_h": str(reserved), "equal_bin_fraction": list(map(str, equal)),
                                "exposure_weighted_bounds": bounds,
                                "numeric_bins": {name: list(map(str, box)) for name, box in by_bin.items()},
                                "missing_bins": [name for name in printed if name not in by_bin]}
            if site not in dual:
                cohorts[site] = (observed, equal, bands)
        pairs, counts = [], Counter()
        for a, b in combinations(cohorts, 2):
            observed, equal = (difference(cohorts[a][i], cohorts[b][i]) for i in (0, 1))
            bins = [difference(x, y) for x, y in zip(cohorts[a][2], cohorts[b][2], strict=True)]
            arbitrary = (min(low for low, _ in bins), max(high for _, high in bins))
            flip = relation(observed)*relation(equal) == -1
            opposite = {relation(band) for band in bins} >= {-1, 1}
            pairs.append({"sites": [a, b], "observed_difference": list(map(str, observed)),
                          "equal_bin_difference": list(map(str, equal)), "any_shared_mix_difference": list(map(str, arbitrary)),
                          "equal_bin_reversal": flip, "opposite_order_in_two_bins": opposite})
            counts["pairs"] += 1
            counts["equal_bin_reversals"] += flip
            counts["opposite_order_across_bins"] += opposite
            counts["guaranteed_same_order_for_all_shared_mixes"] += relation(arbitrary) != 0
        out[rounding] = {"sites": sites, "pairs": pairs, "pair_summary": dict(counts)}
    return marker | {"matched_bins_F": matched, "rounding_models": out}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action", choices=("seal", "capture", "replay", "audit"))
    cli.add_argument("--freeze-sha256")
    cli.add_argument("--study-sha256")
    args = cli.parse_args()
    plan, prior, method = bind()
    if args.action == "seal":
        need(not OUT.exists(), "fresh auxiliary-runtime study")
        claim(FREEZE, method)
        print(digest(FREEZE))
        return
    need(digest(FREEZE) == args.freeze_sha256 and read(FREEZE) == method, "pinned weather-standardization method")
    marker = {"study": plan["study"], "freeze_sha256": args.freeze_sha256}
    first, result = OUT / "first-attempt.json", OUT / "study.json"
    if args.action == "capture":
        OUT.mkdir()
        claim(first, marker)
        claim(result, evaluate(plan, prior, marker))
        print(digest(result))
        return
    need(read(first) == marker and digest(result) == args.study_sha256, "pinned first weather result")
    if args.action == "replay":
        need(result.read_bytes() == emit(evaluate(plan, prior, marker)), "byte-identical weather replay")
        print(args.study_sha256)
    else:
        from audit_weather import audit
        proof = audit(plan, prior, read(result), marker)
        sys.stdout.buffer.write(emit(proof | marker | {"study_sha256": args.study_sha256}))


if __name__ == "__main__":
    main()
