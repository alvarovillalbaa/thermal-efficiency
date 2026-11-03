"""Predeclared paired, service-matched analysis of the retained EN-04 ledger."""

import csv
import gzip
import io
import json
import random
from statistics import mean

from study import ROOT, encode, sha


def summarize(ledger):
    rows = ledger["rows"]
    index = {(r["scenario_id"], r["architecture"], r["controller"]): r for r in rows}
    comparisons = []
    for use in ("heating", "cooling", "process"):
        contrasts = [("architecture", arch, c, "reference", c, "electrical_kwh")
                     for arch in ("recovery", "storage", "recovery-storage") for c in ("rule", "predictive")]
        contrasts += [("controller", arch, "predictive", arch, "rule", "cost_eur")
                      for arch in ("reference", "recovery", "storage", "recovery-storage")]
        for kind, arch, c, reference, rc, metric in contrasts:
            effects, energy_effects, rejected = [], [], 0
            for candidate in rows:
                if candidate["use_case"] != use or candidate["fault"] != "nominal" or candidate["architecture"] != arch or candidate["controller"] != c:
                    continue
                baseline = index[(candidate["scenario_id"], reference, rc)]
                eligible = candidate["status"] == baseline["status"] == "feasible"
                if eligible:
                    eligible = all(abs(candidate["metrics"][k]-baseline["metrics"][k]) < 1e-6 for k in ("heating_kwh", "cooling_kwh"))
                if not eligible:
                    rejected += 1
                    continue
                cm, bm = candidate["metrics"], baseline["metrics"]
                effects.append(100*(cm[metric]/bm[metric]-1))
                energy_effects.append(100*(cm["electrical_kwh"]/bm["electrical_kwh"]-1))
            rng = random.Random(404)
            bootstrap = sorted(mean(rng.choices(effects, k=len(effects))) for _ in range(1000)) if effects else []
            comparisons.append({"use_case": use, "contrast": kind, "architecture": arch,
                                "controller": c, "reference_architecture": reference, "reference_controller": rc,
                                "metric": metric, "scheduled_pairs": 9, "eligible_pairs": len(effects), "ineligible_pairs": rejected,
                                "mean_change_pct": mean(effects) if effects else None,
                                "minimum_change_pct": min(effects) if effects else None, "maximum_change_pct": max(effects) if effects else None,
                                "block_reweighting_95_band_pct": [bootstrap[24], bootstrap[974]] if bootstrap else None,
                                "mean_electrical_change_pct": mean(energy_effects) if effects else None})
    faults = {}
    for fault in sorted({r["fault"] for r in rows}):
        group = [r for r in rows if r["fault"] == fault]
        faults[fault] = {"scheduled": len(group), "attempted": len(group), "unattempted": 0,
                         "feasible": sum(r["status"] == "feasible" for r in group),
                         "infeasible": sum(r["status"] == "infeasible" for r in group),
                         "errors": sum(r["status"] == "error" for r in group),
                         "planning_fallback_runs": sum(r.get("metrics", {}).get("planning_fallback", False) for r in group),
                         "domain_fallback_intervals": sum(r.get("metrics", {}).get("fallback_intervals", 0) for r in group)}
    return {"protocol_id": ledger["protocol_id"], "ledger_sha256": sha(ROOT/"results/main/ledger.json.gz"),
            "scheduled_count": len(rows), "attempted_count": len(rows), "unattempted_count": 0,
            "designed_nominal_day_blocks": 27, "measured_independent_units": 0,
            "comparisons": comparisons, "fault_accounting": faults,
            "interval_interpretation": "Whole designed-day reweighting, not population confidence or operational reliability"}


def render(summary):
    out = io.StringIO()
    fields = [k for k in summary["comparisons"][0] if k != "block_reweighting_95_band_pct"]
    writer = csv.DictWriter(out, fieldnames=fields, lineterminator="\n", extrasaction="ignore")
    writer.writeheader()
    writer.writerows(summary["comparisons"])
    csv_text = out.getvalue()
    selected = [r for r in summary["comparisons"] if r["contrast"] == "controller" and r["architecture"] in ("storage", "recovery-storage")]
    bars = []
    for i, r in enumerate(selected):
        x, y = 280, 55+i*50
        cost, energy = r["mean_change_pct"], r["mean_electrical_change_pct"]
        label = f"{r['use_case']} / {r['architecture']}"
        bars.append(f'<text x="10" y="{y+12}" font-size="13">{label}</text>')
        for value, color, offset in ((cost, "#225ea8", 0), (energy, "#c45416", 18)):
            width = abs(value)*12
            bars.append(f'<rect x="{x-width if value < 0 else x}" y="{y+offset}" width="{width}" height="14" fill="{color}"/><text x="{x+130}" y="{y+offset+12}" font-size="12">{value:.2f}%</text>')
    svg = '<svg xmlns="http://www.w3.org/2000/svg" width="650" height="420" role="img" aria-label="Synthetic cost and energy change of predictive versus rule control"><rect width="650" height="420" fill="white"/><text x="10" y="22" font-size="16">Predictive versus tuned rule: cost (blue), energy (orange)</text><line x1="280" x2="280" y1="40" y2="370" stroke="black"/>'+''.join(bars)+'<text x="10" y="405" font-size="12">Synthetic designed cases only; matched useful thermal service.</text></svg>\n'
    return {"reports/comparison.json": encode(summary), "reports/comparison.csv": csv_text.encode(), "reports/cost-energy.svg": svg.encode()}


def run(replay=False):
    ledger = json.loads(gzip.decompress((ROOT/"results/main/ledger.json.gz").read_bytes()))
    outputs = render(summarize(ledger))
    for name, data in outputs.items():
        p = ROOT/name
        if replay:
            if p.read_bytes() != data:
                raise ValueError(f"report drift: {name}")
        else:
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_bytes(data)
    print(json.dumps({"comparisons": 30, "report_mode": "replay" if replay else "generate"}))


if __name__ == "__main__":
    import sys
    run("--replay" in sys.argv)
