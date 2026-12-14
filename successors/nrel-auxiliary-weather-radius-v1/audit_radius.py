"""Check literal rounded contrasts and exact transportation duals."""

from collections import Counter
from fractions import Fraction as Q
from itertools import combinations

from run_radius import need, summarize, tie
from audit_weather import printed_box, second_table


def verify_transport(positions, effects, card, counts):
    radius = card["radius_F"]
    need(card["strict_reverse_possible"] == (min(effects) < 0), "literal strict reversal criterion")
    if radius is None:
        need(min(effects) > 0, "strictly positive difference at every destination")
        counts["unreachable_ties_checked"] += 1
        return
    radius, weight = Q(radius), Q(card["shadow_cost_F_per_fraction"])
    need(radius > 0 and weight > 0, "positive transport and supporting price")
    n = len(positions)
    outgoing, net, cost, seen = Counter(), Q(0), Q(0), set()
    for i, j, raw in card["tie_arcs"]:
        mass = Q(raw)
        need(0 <= i < n and 0 <= j < n and mass > 0 and (i, j) not in seen, "valid unique transport arc")
        seen.add((i, j))
        outgoing[i] += mass
        net += mass*effects[j]
        cost += mass*abs(positions[i]-positions[j])
    need(len(outgoing) == n and all(m == Q(1, n) for m in outgoing.values()) and net == 0 and cost == radius,
         "attaining tie from the literal uniform distribution")
    per_origin = [min(abs(a-b)+weight*d for b, d in zip(positions, effects, strict=True)) for a in positions]
    need(sum(per_origin)/n == radius, "dual lower bound meets the tie witness")
    counts["transport_duals_checked"] += 1
    counts["literal_transport_arcs_checked"] += n*n


def controls():
    counts = Counter()
    for spots, effects, expected in (
        ((0, 4), (3, -1), Q(1)), ((0, 4), (3, 0), Q(2)),
        ((0, 4), (3, 1), None), ((0, 4, 8), (5, 1, -1), Q(2)),
    ):
        positions, effects = tuple(map(Q, spots)), tuple(map(Q, effects))
        card = tie(positions, effects)
        need(card["radius_F"] == (str(expected) if expected is not None else None), "literal toy transport threshold")
        verify_transport(positions, effects, card, counts)
    return 4


def audit(plan, previous, prior, observed, saved, marker):
    need(all(saved[k] == v for k, v in marker.items()), "same pinned result")
    source = second_table(previous)
    modes = observed["rounding_models"]
    labels = previous["common_bins_F"]
    need(saved["matched_bins_F"] == labels and saved["source_rounding_models"] == sorted(modes), "same supported bins and display models")
    centres = [Q(int(b)+int(a), 2) for a, b in (label.split("_") for label in labels)]
    need(list(map(Q, saved["centres_F"])) == centres, "literal bin midpoints")
    site_bands = {}
    for site, (total, entries) in source.items():
        bands = {}
        for mode, archive in modes.items():
            boxes = {k: printed_box(h, p, mode) for k, (h, p) in entries.items() if p != "NA"}
            need(sum(a/p for a, _, p, _ in boxes.values() if a) < Q(total)+Q(1, 2),
                 "any chosen endpoints can coexist within the literal data-hour cap")
            literal = [boxes[b][2:] for b in labels]
            need(literal == [tuple(map(Q, archive["sites"][str(site)]["numeric_bins"][b][2:])) for b in labels],
                 "literal display endpoints agree with the weather study")
            bands[mode] = literal
        need(bands["as_printed"] == bands["tenths_for_all_aux_hours"], "the share corners agree in both hour-rounding models")
        if site not in prior["missing_system_data_sites"]:
            site_bands[site] = bands["as_printed"]

    counts = Counter(authoritative_table_sites=len(source), toy_transport_controls=controls())
    references = modes["as_printed"]["pairs"]
    for (a, b), row, parent in zip(combinations(sorted(site_bands), 2), saved["pairs"], references, strict=True):
        need(row["sites"] == parent["sites"] == [a, b], "same pair roster and orientation")
        differences = [{x-y for x in left for y in right} for left, right in zip(site_bands[a], site_bands[b], strict=True)]
        lo, hi = sum(map(min, differences))/len(centres), sum(map(max, differences))/len(centres)
        sign = 1 if lo > 0 else -1 if hi < 0 else 0
        need(sign != 0 and row["equal_bin_sign"] == sign and (lo, hi) == tuple(map(Q, parent["equal_bin_difference"]))
             and row["site_specific_order_reversed_at_equal_bins"] == parent["equal_bin_reversal"], "same strict reference ordering")
        corners = [{sign*x for x in interval} for interval in differences]
        verify_transport(centres, list(map(min, corners)), row["first_possible_tie"], counts)
        verify_transport(centres, list(map(max, corners)), row["first_rounding_robust_tie"], counts)
        counts["site_pairs_checked"] += 1
    need(counts["site_pairs_checked"] == saved["pair_count"] == 55, "exact all-electric census")
    need(saved["summary_by_budget_F"] == summarize(saved["pairs"], plan["transport_budget_F"]), "match audited classifications")
    return {"status": "PASS", "counts": counts}
