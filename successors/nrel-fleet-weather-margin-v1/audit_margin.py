"""Verify exact LP certificates, fleet mixtures and cardinality covers."""

from collections import Counter
from fractions import Fraction as Q
from itertools import accumulate, pairwise

from audit_fleet import build_program, check_lp
from run_fleet import need


def cover(full, k, claims, margin):
    # Each certified cut imposes an upper bound on every subset containing it.
    cuts = sorted({cut for cap, cut, _ in claims.values() if cap <= margin}, key=lambda t: (t.bit_count(), t))
    pending = {full}
    visited = set()
    while pending:
        mask = pending.pop()
        visited.add(mask)
        cut = next((t for t in cuts if t & mask == t), None)
        need(cut is not None, "dual covers every remaining candidate subset")
        if mask.bit_count() > k:
            for pos in range(full.bit_count()):
                bit = 1 << pos
                if cut & bit and (child := mask - bit) not in visited:
                    pending.add(child)
    return len(visited)


def literal_scores(literal, sites, pairs, centres, gaps, budget, equal_mean):
    weights = {int(site): list(map(Q, w)) for site, w in literal.items()}
    uniform = Q(1, len(centres))
    need(weights.keys() == sites.keys()
         and all(len(w) == len(centres) and min(w) >= 0 and sum(w) == 1 for w in weights.values()),
         "literal witness has valid weather per site")
    need(all(sum(row) == len(sites) * uniform for row in zip(*weights.values(), strict=True)),
         "literal witness keeps the pooled uniform weather")
    for w in weights.values():
        prefix = list(accumulate(v - uniform for v in w))[:-1]
        need(sum(abs(u) * g for u, g in zip(prefix, gaps, strict=True)) <= budget,
             "literal witness obeys each transport budget")
        if equal_mean:
            need(sum(t * w for t, w in zip(centres, w, strict=True)) == uniform * sum(centres),
                 "literal witness keeps the uniform mean at each site")
    scores = {}
    for high, low in pairs:
        upper = sum(w * v[1] for w, v in zip(weights[high], sites[high], strict=True))
        lower = sum(w * v[0] for w, v in zip(weights[low], sites[low], strict=True))
        scores[high, low] = lower - upper
    return scores


def audit_case(plan, case, saved, pairs, sites, centres, gaps, budget, mean, counts):
    c, b, _ = build_program(centres, budget, mean, [(0, 1)], [], sites, False)
    extrema = {}
    for site, data in sites.items():
        bounds = []
        for label, index, direction in (("minimum_upper", 1, -1), ("maximum_lower", 0, 1)):
            curve = [p[index] for p in data]
            coefs = [direction * (a - b) for a, b in pairwise(curve)]
            _, _, value = check_lp(saved["extrema"][str(site)][label], c, b, coefs + [-v for v in coefs])
            bounds.append(sum(curve) / len(curve) + direction * value)
            counts["candidate_extremum_certificates"] += 1
        extrema[site] = bounds
    candidates = [(high, low) for high, low in pairs if extrema[high][0] < extrema[low][1]]
    need([list(p) for p in candidates] == case["candidate_pairs"] == saved["candidate_pairs"],
         "candidate screen excludes only pairs that cannot reverse")
    full = (1 << len(candidates)) - 1
    certs = {}
    for key, proof in case["certificates"].items():
        mask = int(key)
        need(0 < mask <= full, "valid subset mask")
        edges = [p for i, p in enumerate(candidates) if mask & (1 << i)]
        active = sorted({item for p in edges for item in p})
        blocks = [(site, 1) for site in active]
        if len(active) < len(sites):
            blocks.append((None, len(sites) - len(active)))
        c, b, shift = build_program(centres, budget, mean, blocks, edges, sites, True)
        _, d, score = check_lp(proof, c, b, [0] * (len(c) - 1) + [1])
        cap = score - shift
        weights = d[-len(edges):]
        need(sum(weights) == 1 and -Q(proof["minimum_maximum_adverse_contrast"]) == cap,
             "dual support proves exact margin bound")
        edge_bits = (1 << i for i in range(len(candidates)) if mask & (1 << i))
        cut = sum(bit for bit, weight in zip(edge_bits, weights, strict=True) if weight > 0)
        need(cut != 0, "valid nonempty upper-cover cut")
        certs[mask] = cap, cut, edges
        counts["subset_lp_certificates"] += 1
    need(len(certs) <= plan["max_certificates_per_case"], "registered certificate budget")

    margins = {int(k): Q(row["margin_share"]) for k, row in case["margin_by_count"].items()}
    need(set(margins) == set(range(1, saved["maximum"] + 1)) and min(margins.values()) > 0,
         "complete strictly attainable cardinality frontier")
    for k, margin in margins.items():
        row = case["margin_by_count"][str(k)]
        mask = row["witness_mask"]
        cap, _, edges = certs[mask]
        literal = literal_scores(row["weather"], sites, pairs, centres, gaps, budget, mean)
        need(len(edges) >= k and min(literal[p] for p in edges) == cap == margin,
             "literal witness attains the claimed reversal margin")
        counts["all_pair_witness_scores"] += len(literal)
        counts["dual_cover_nodes"] += cover(full, k, certs, margin)
    floors = {v: max((k for k, s in margins.items() if s * 100 >= Q(v)), default=0)
              for v in plan["report_margin_floors_percentage_points"]}
    need(case["counts_by_margin_floor_pp"] == floors, "reported margin floor counts")
    counts["cardinalities"] += len(margins)


def audit(plan, original_plan, weather, base, radius, earlier, result, marker):
    labels = weather["common_bins_F"]
    centres = [sum(map(Q, label.split("_"))) / 2 for label in labels]
    need(list(map(Q, result["centres_F"])) == centres and labels == radius["matched_bins_F"],
         "bin centres obtained from literal temperature intervals")
    gaps = [b - a for a, b in pairwise(centres)]
    pair_rows = radius["pairs"]
    pairs = [tuple(row["sites"] if row["equal_bin_sign"] > 0 else row["sites"][::-1]) for row in pair_rows]
    participants = {i for p in pairs for i in p}
    models = list(base["rounding_models"].values())
    need(len(participants) == 11 and len(set(pairs)) == 55 and len(models) == 2, "eleven sites and 55 unique pairs")

    def endpoints(model, site):
        return [tuple(map(Q, model["sites"][str(site)]["numeric_bins"][label][2:])) for label in labels]

    sites = {site: endpoints(models[0], site) for site in participants}
    for site in sites:
        need(sites[site] == endpoints(models[1], site), "both archived rounding conventions yield the same endpoints")
    need(all(result[k] == v for k, v in marker.items()) and set(result["arms"]) == set(plan["arms"]),
         "verified study identity and both balance conditions")
    counts = Counter()
    for arm, cases in result["arms"].items():
        need(set(cases) == set(plan["per_site_budgets_F"]), "all registered per-site temperature budgets")
        for label, case in cases.items():
            audit_case(plan, case, earlier["arms"][arm][label], pairs, sites, centres, gaps, Q(label),
                       arm.endswith("equal_mean"), counts)
    return {"status": "PASS", "sites": len(sites), "site_pairs": len(pairs), "counts": dict(counts)}
