"""Verify joint contrasts with direct transportation certificates."""

from collections import Counter
from copy import deepcopy
from fractions import Fraction as Q
from itertools import combinations
import json

from audit_radius import verify_transport
from audit_weather import printed_box, second_table
from run_joint import emit, need, subset_certificate


def literal_contrasts(weather, rest, base, radius):
    source = second_table(weather)
    modes = base["rounding_models"]
    labels = radius["matched_bins_F"]
    sites = {}
    need(labels == weather["common_bins_F"] and radius["source_rounding_models"] == sorted(modes),
         "same physical bins and printed rounding roles")
    for site, (total, entries) in source.items():
        matched = []
        for label, archive in modes.items():
            boxes = {k: printed_box(h, p, label) for k, (h, p) in entries.items() if p != "NA"}
            need(sum(a/p for a, _, p, _ in boxes.values() if a) < Q(total)+Q(1,2),
                 "literal endpoints fit the site data-hour cap")
            bands = [boxes[b][2:] for b in labels]
            need(bands == [tuple(map(Q, archive["sites"][str(site)]["numeric_bins"][b][2:])) for b in labels],
                 "same audited display share endpoints")
            matched.append(bands)
        need(matched[0] == matched[1], "the two rounding models have identical share bands")
        if site not in rest["missing_system_data_sites"]:
            sites[site] = matched[0]
    return sites


def transport(centres, weights):
    """Direct monotone coupling between the two cumulative distributions."""
    i = 0
    uniform = Q(1, len(centres))
    available = uniform
    cost = Q(0)
    for destination, required in zip(centres, weights, strict=True):
        while required:
            send = min(available, required)
            cost += send * abs(centres[i]-destination)
            available -= send
            required -= send
            if not available:
                available = uniform
                i += 1
    need(i == len(centres), "same total outgoing uniform mass")
    return cost


def verify(curves, positions, budget, row):
    weights = list(map(Q, row["heating_weights"]))
    value = Q(row["minimum_maximum_adverse_contrast"])
    need(len(weights) == len(positions) and all(w >= 0 for w in weights) and sum(weights) == 1,
         "one common probability mixture")
    cost = transport(positions, weights)
    need(cost == Q(row["transport_F"]) <= budget, "exact independently integrated transport cost")
    need(max(sum(w*d for w, d in zip(weights, e, strict=True)) for e in curves) == value,
         "one common mixture attains the largest subset contrast")
    coefficients = list(map(Q, row["contrast_weights"]))
    price = Q(row["transport_price"])
    need(price >= 0 and min(coefficients) >= 0 and sum(coefficients) == 1 and len(coefficients) == len(curves),
         "valid supporting contrast and transport price")
    mixture = [sum(w*d for w, d in zip(coefficients, values, strict=True)) for values in zip(*curves, strict=True)]
    lower = sum(min(d + price*abs(a-b) for d, b in zip(mixture, positions, strict=True))
                for a in positions)/len(positions) - price*budget
    need(lower == value, "independent transport bound matches the shared primal witness")
    return value


def controls():
    positions = [Q(0), Q(4)]
    increasing, decreasing, shifted = [(Q(a), Q(b)) for a, b in ((-1, 3), (3, -1), (2, -2))]
    fixtures = (([decreasing], Q(2), Q(-1)), ([decreasing], Q(1), Q(0)),
                ([increasing, decreasing], Q(2), Q(1)), ([decreasing, shifted], Q(2), Q(-1)))
    for curves, budget, optimum in fixtures:
        row = subset_certificate(curves, positions, budget)
        need(verify(curves, positions, budget, row) == optimum, "exact complementary and incompatible controls")
    bad = deepcopy(row)
    bad["contrast_weights"] = [-1, 2]
    try:
        verify(curves, positions, budget, bad)
    except ValueError:
        return len(fixtures)
    raise ValueError("invalid supporting weights were accepted")


def audit(plan, weather, rest, base, radius, saved, marker):
    need(all(saved[k] == v for k, v in marker.items()) and set(saved["cases"]) == set(plan["budgets_F"]),
         "same frozen budget study")
    sites = literal_contrasts(weather, rest, base, radius)
    positions = tuple(Q(sum(map(int, key.split("_"))), 2) for key in radius["matched_bins_F"])
    need(tuple(map(Q, saved["centres_F"])) == positions and len(sites) == 11 and len(positions) == 6,
         "all eleven sites and six bin centres")
    curves = {}
    counts = Counter()
    for (a, b), row in zip(combinations(sorted(sites), 2), radius["pairs"], strict=True):
        need(row["sites"] == [a, b], "complete sorted reference pair identity")
        literal = [{x-y for x in h for y in l} for h, l in zip(sites[a], sites[b], strict=True)]
        sign = row["equal_bin_sign"]
        adverse = [max(sign*d for d in interval) for interval in literal]
        need(sum(min(sign*d for d in interval) for interval in literal) > 0, "strict uniform orientation")
        verify_transport(positions, adverse, row["first_rounding_robust_tie"], counts)
        curves[a, b] = adverse
    subsets_total = 0
    need(len(curves) == saved["audited_pair_count"] == 55, "all individually bounded pairs")
    for label, output in saved["cases"].items():
        budget = Q(label)
        eligible = []
        for row in radius["pairs"]:
            card = row["first_rounding_robust_tie"]
            if card["radius_F"] is not None and Q(card["radius_F"]) < budget and card["strict_reverse_possible"]:
                eligible.append(row["sites"])
        need(eligible == output["candidate_pairs"] and
             output["subsets"].keys() == {str(j) for j in range(1, 2**len(eligible))}, "all and only candidate subsets")
        feasible = []
        for key, proof in output["subsets"].items():
            mask = int(key)
            pairs = [p for i, p in enumerate(eligible) if mask & 2**i]
            value = verify([curves[tuple(p)] for p in pairs], positions, budget, proof)
            if value < 0:
                feasible.append((mask.bit_count(), value, mask))
            subsets_total += 1
        sizes = Counter(n for n, _, _ in feasible)
        largest = max(sizes, default=0)
        selected = [(value, mask) for n, value, mask in feasible if n == largest]
        winner = min(selected)[1] if selected else None
        need(output["feasible_subsets_by_size"] == json.loads(emit(dict(sizes))) and
             output["maximum_simultaneous_reversals"] == largest and
             output["maximum_subset_masks"] == sorted(mask for _, mask in selected) and
             output["best_maximum_subset_mask"] == winner, "exact robust simultaneous maximum and witness")
    return {"status": "PASS", "site_pairs_checked": len(curves), "subsets_checked": subsets_total,
            "individual_transport_bounds": dict(counts), "exact_fixture_controls": controls()}
