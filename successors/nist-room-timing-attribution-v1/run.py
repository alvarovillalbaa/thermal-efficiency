"""Capture or replay the factorial diagnosis of the frozen NIST forecasts."""

import argparse
from fractions import Fraction as Q
from hashlib import sha256
import importlib.util
import json
from pathlib import Path

from attribution import FACTORS, Endpoint, composition, errors, power_regime, summarize


HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
PARENT = HERE.with_name("nist-room-transfer-v1")
RECEIPT = OWNER / "docs/results/2026/11-25/nist-room-transfer-verification.json"
FILES = ("README.md", "protocol.json", "attribution.py", "audit.py", "run.py", "tests/test_attribution.py")


def require(condition, label):
    if not condition:
        raise ValueError(label)


def load(path):
    return json.loads(path.read_bytes())


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def encode(data):
    return (json.dumps(data, sort_keys=True, separators=(",", ":"), default=str) + "\n").encode()


def bind(plan):
    require(digest(RECEIPT) == plan["transfer_receipt_sha256"], "pinned transfer verification receipt")
    evidence = load(RECEIPT)
    require(evidence["status"] == "PASS", "accepted inherited transfer results")
    for name, pin in evidence["files_sha256"].items():
        require(digest(OWNER / name) == pin, f"unchanged transfer evidence {name}")
    for name, pin in load(PARENT / "freeze.json")["files_sha256"].items():
        require(digest(PARENT / name) == pin, f"unchanged transfer code {name}")
    spec = importlib.util.spec_from_file_location("bound_room_transfer", PARENT / "run.py")
    parent = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(parent)
    return parent, load(PARENT / "protocol.json"), load(PARENT / "results/study.json")


def factorial_rows(rows, lead, history, delay, cards, source, threshold):
    result = []
    for label, path in rows:
        old, delayed = source.observation(label, path, lead, history, delay, delay)
        new, latest = source.observation(label, path, lead, history, delay, 0)
        require(old == new, "unchanged stale room state")
        values = errors(old - path[-1].target, delayed, latest, cards)
        issue_month = (label + source.HOUR).month
        result.append(Endpoint(issue_month, power_regime(delayed, latest, threshold), values))
    return result


def check_parent(rows, summary, reference, source):
    require(summary["issues"] == reference["issues"], "original partition size")
    for i, arm in ((0, "age_aware"), (7, "timely_drivers")):
        score = source.metrics([row.errors[i] for row in rows])
        require(json.loads(encode(score)) == reference["scores"][arm], "exact original forecast error statistics")
        require(score["MAE_K"] == summary["factorial_MAE_K"][i], "same aggregated anchor")


def calculate(plan, source, parent_plan, prior_transfer, pin):
    old, accepted = source.bind(parent_plan)
    paths = source.bodies(parent_plan)
    parent, design, _, _, stamps, edges, bounds = source.source(old)
    scorer, hourly, prior, _, fields, reader, _ = parent.bind(design)
    other, other_edges, other_bounds, raw_counts = source.year2(
        parent_plan, parent, hourly, prior, fields, paths, reader, scorer)
    delay = plan["room_and_delayed_driver_age_extra_hours"]
    history = max(parent_plan["extra_delay_hours"])
    threshold = Q(plan["hvac_power_threshold_kW"])
    require(delay == 1 and delay in parent_plan["extra_delay_hours"]
            and plan["matched_utc_issue_months"] == parent_plan["comparison_utc_months"]
            and threshold * 1000 == prior["low_power_limit_W"], "unchanged age, months and power screen")
    result, checked, factorial_issues = {}, 0, 0
    for name, series in sorted(edges.items()):
        result[name] = {}
        for lead in plan["horizons_hours"]:
            key = str(lead)
            p = accepted["rooms"][name][key]
            reference = prior_transfer["rooms"][name][key]
            source_fit = p["delays"][str(delay)]["fits"]
            cards = tuple(parent.convert(source_fit[k]) for k in ("age_aware", "timely_drivers"))
            history_1 = source.admitted(stamps, series, bounds, history, lead)
            history_2 = source.admitted(other, other_edges[name], other_bounds, history, lead)
            require(history_1[1:] == (p["dispositions"], p["issue_tape_sha256"])
                    and history_2[1:] == (reference["year2_dispositions"], reference["year2_issue_tape_sha256"]),
                    "exact two-year issue tapes and disposition")
            matches, groups = {}, {}
            for year, (rows, _, _) in zip(("year1", "year2"), (history_1, history_2), strict=True):
                points = factorial_rows(rows["test"], lead, history, delay, cards, source, threshold)
                factorial_issues += len(points)
                matches[year] = [r for r in points if r.month in plan["matched_utc_issue_months"]]
                groups[year] = {}
                for block, items in (("all", points), ("common_months", matches[year])):
                    value = summarize(items)
                    check_parent(items, value, reference["delays"][str(delay)][year][block], source)
                    groups[year][block] = value
                    checked += 2
            earliest, latest = (groups[y]["common_months"] for y in ("year1", "year2"))
            shift = {k: latest["contributions_K"][k] - earliest["contributions_K"][k] for k in FACTORS}
            total = latest["total_K"] - earliest["total_K"]
            mixed = {label: composition(matches["year1"], matches["year2"],
                                        plan["minimum_overlap_issues_per_year"], month)
                     for label, month in (("utc_month_and_power", True), ("power_only", False))}
            require(total == sum(shift.values()) and all(v["total_shift_K"] == total for v in mixed.values()),
                    "cross-year factorial and composition closure")
            result[name][key] = {**groups, "cross_year_common_months": {
                "factor_shift_K": shift, "total_shift_K": total, "composition": mixed}}
    require(checked == 32 and factorial_issues == (prior_transfer["counts"]["year1_matched_windows"]
                                                  + prior_transfer["counts"]["year2_matched_windows"]),
            "complete transfer cardinality")
    return {"status": "PASS", "version": plan["version"], "freeze_sha256": pin,
            "counts": {"anchor_score_groups_checked": checked, "factorial_issues": factorial_issues,
                       "mixed_and_anchor_forecasts": 8 * factorial_issues, "year2_channel_rows": raw_counts},
            "rooms": result}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action", choices=("freeze", "capture", "replay"))
    cli.add_argument("--freeze-sha256")
    args = cli.parse_args()
    plan = load(HERE / "protocol.json")
    source = bind(plan)
    path = HERE / "freeze.json"
    payload = {"version": plan["version"], "before_first_mixed_timing_scores": True,
               "files_sha256": {name: digest(HERE / name) for name in FILES}}
    if args.action == "freeze":
        with path.open("xb") as stream:
            stream.write(encode(payload))
        print(digest(path))
        return
    pin = args.freeze_sha256
    require(digest(path) == pin and load(path) == payload, "external pin and unchanged timing diagnosis")
    out = HERE / "results"
    if args.action == "capture":
        out.mkdir()

    def retain(name, value):
        output, body = out / name, encode(value)
        if args.action == "capture":
            with output.open("xb") as stream:
                stream.write(body)
        else:
            require(output.read_bytes() == body, f"byte-identical replay {name}")

    retain("first-attempt.json", {"freeze_sha256": pin, "exclusive": True})
    value = calculate(plan, *source, pin)
    retain("study.json", value)
    print(json.dumps({"status": "PASS", "counts": value["counts"], "study_sha256": digest(out / "study.json")}))


if __name__ == "__main__":
    main()
