"""Compute all certified fleet reversal margins with exact subset covers."""

import argparse
from fractions import Fraction as Q
from itertools import pairwise
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
PARENT = HERE.with_name("nrel-fleet-weather-reversals-v1")
RECEIPT = OWNER / "docs/results/2026/12-03/nrel-fleet-weather-reversals-verification.json"
FREEZE = HERE / "freeze.json"
OUT = HERE / "results"

sys.path.insert(0, str(PARENT))
import run_fleet as parent
from run_fleet import claim, digest, encode, extract_curves, members, need, read, subset_lp, value_certificate, weather_weights


def bind():
    plan = read(HERE / "protocol.json")
    receipt = read(RECEIPT)
    pin = plan["fleet_verification_sha256"]
    need(pin == digest(RECEIPT) and receipt["exact_replay"] and receipt["gitless"]
         and receipt["status"] == receipt["independent_audit"]["status"] == "PASS", "certified fleet parent")
    paths = receipt["files_sha256"] | {str(RECEIPT.relative_to(OWNER)): pin}
    for path, want in paths.items():
        src = OWNER / path
        need(src.resolve() == src and src.is_relative_to(OWNER) and digest(src) == want, "confined verified fleet inputs")
    original_plan, weather, base, radius, _, inherited = parent.bind()
    before = parent.OUT / "study.json"
    need(read(parent.FREEZE) == inherited and digest(parent.FREEZE) == receipt["freeze_sha256"]
         and digest(before) == receipt["study_sha256"], "same certified fleet cases")
    need(all(plan[k] == original_plan[k] for k in ("arms", "per_site_budgets_F")), "same fleet scope")
    names = ("README.md", "protocol.json", "run_margin.py", "audit_margin.py")
    method = {"study": plan["study"], "source_sha256": paths, "files_sha256": {p: digest(HERE / p) for p in names}}
    return plan, original_plan, weather, base, radius, read(before), method


def bits(mask):
    while mask:
        bit = mask & -mask
        yield bit
        mask ^= bit


def register(records, mask, proof):
    included = list(bits(mask))
    dual = proof["dual"][-len(included):]
    need(sum(map(Q, dual)) == 1, "unit dual mass across comparisons")
    cut = sum(bit for bit, weight in zip(included, dual, strict=True) if Q(weight) > 0)
    need(cut != 0, "nonempty supported comparison cut")
    records[mask] = (-Q(proof["minimum_maximum_adverse_contrast"]), cut, proof)


def frontier(plan, original_plan, sites, gaps, budget, mean, earlier):
    candidates = [tuple(pair) for pair in earlier["candidate_pairs"]]
    full = (1 << len(candidates)) - 1
    records = {}
    for mask, proof in earlier["certificates"].items():
        register(records, int(mask), proof)
    maximum = earlier["maximum"]
    need(maximum > 0 and records[earlier["selected_mask"]][0] > 0, "parent strict reversal witness")
    rows = {}

    def best(k):
        bound, witness = max((value, -m) for m, (value, _, _) in records.items() if m.bit_count() >= k)
        visit, visited = [full], set()
        while visit:
            mask = visit.pop()
            if mask in visited:
                continue
            visited.add(mask)
            cuts = [cut for value, cut, _ in records.values() if value <= bound and cut & mask == cut]
            if cuts:
                cut = min(cuts, key=lambda x: (x.bit_count(), x))
            else:
                if mask not in records:
                    need(len(records) < plan["max_certificates_per_case"], "registered subset certificate budget")
                    chosen = members(mask, candidates)
                    matrix, limits, obj, shift, _, _ = subset_lp(sites, chosen, gaps, budget, mean)
                    proof = value_certificate(matrix, limits, obj, original_plan["maximum_pivots_per_lp"])
                    proof["minimum_maximum_adverse_contrast"] = shift - proof["objective"]
                    register(records, mask, proof)
                value, cut, _ = records[mask]
                bound, witness = max((bound, witness), (value, -mask))
            # A better subset must omit at least one member of the dual cut.
            if mask.bit_count() > k:
                visit.extend(mask ^ bit for bit in bits(cut))
        return bound, -witness

    for k in range(maximum, 0, -1):
        bound, mask = best(k)
        chosen = members(mask, candidates)
        active = sorted({site for pair in chosen for site in pair})
        primal = list(map(Q, records[mask][2]["primal"]))
        literal = weather_weights(primal, active, sites, gaps)
        rows[k] = {"margin_share": bound, "witness_mask": mask, "weather": literal}
    floors = {floor: max((k for k, row in rows.items() if 100 * row["margin_share"] >= Q(floor)), default=0)
              for floor in plan["report_margin_floors_percentage_points"]}
    return {"candidate_pairs": candidates, "margin_by_count": rows, "counts_by_margin_floor_pp": floors,
            "certificates": {mask: proof for mask, (_, _, proof) in records.items()}}


def build(plan, original_plan, weather, base, radius, earlier, marker):
    centres = list(map(Q, radius["centres_F"]))
    gaps = [b - a for a, b in pairwise(centres)]
    sites, pairs = extract_curves(base, radius)
    need(len(sites) == 11 and len(pairs) == 55 and weather["common_bins_F"] == radius["matched_bins_F"],
         "all eleven sites, six bins and pair identities retained")
    arms = {}
    for arm in plan["arms"]:
        cases = {}
        mean = arm.endswith("equal_mean")
        for label in plan["per_site_budgets_F"]:
            cases[label] = frontier(plan, original_plan, sites, gaps, Q(label), mean, earlier["arms"][arm][label])
        arms[arm] = cases
    return marker | {"centres_F": centres, "arms": arms}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action", choices=("seal", "capture", "replay", "audit"))
    cli.add_argument("--freeze-sha256")
    cli.add_argument("--study-sha256")
    args = cli.parse_args()
    *inputs, method = bind()
    if args.action == "seal":
        need(not OUT.exists(), "fresh fleet margin study")
        claim(FREEZE, method)
        print(digest(FREEZE))
        return
    need(read(FREEZE) == method and digest(FREEZE) == args.freeze_sha256, "pinned fleet margin method")
    marker = {"study": method["study"], "freeze_sha256": args.freeze_sha256}
    first, study = OUT / "first-attempt.json", OUT / "study.json"
    if args.action == "capture":
        OUT.mkdir()
        claim(first, marker)
        claim(study, build(*inputs, marker))
        print(digest(study))
        return
    need(read(first) == marker and digest(study) == args.study_sha256, "pinned fleet margin outcome")
    if args.action == "replay":
        need(encode(build(*inputs, marker)) == study.read_bytes(), "byte-identical fleet margin replay")
        print(args.study_sha256)
    else:
        from audit_margin import audit
        proof = audit(*inputs, read(study), marker)
        sys.stdout.buffer.write(encode(proof | {"study_sha256": args.study_sha256}))


if __name__ == "__main__":
    main()
