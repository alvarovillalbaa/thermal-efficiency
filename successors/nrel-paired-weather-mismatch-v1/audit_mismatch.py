"""Check paired-weather tie and minimum certificates from literal source boxes."""

from collections import Counter
from fractions import Fraction as Q
from itertools import accumulate, combinations, pairwise, product

from audit_weather import printed_box, second_table
from run_radius import need
from run_mismatch import summarize


def reference_sites(weather, rest, base):
    source = second_table(weather)
    labels = weather["common_bins_F"]
    sites = {}
    for site,(total,entries) in source.items():
        reports = []
        for mode, archive in base["rounding_models"].items():
            boxes = {k: printed_box(h,p,mode) for k,(h,p) in entries.items() if p != "NA"}
            need(sum(a/p for a,_,p,_ in boxes.values() if a) < Q(total)+Q(1,2), "simultaneous endpoints fit measured total hours")
            ranges = [boxes[b][2:] for b in labels]
            check = [tuple(map(Q,archive["sites"][str(site)]["numeric_bins"][b][2:])) for b in labels]
            need(ranges == check, "same literal percentages under each reading model")
            reports.append(ranges)
        need(all(report == reports[0] for report in reports), "identical share endpoints under both hour-rounding models")
        if site not in rest["missing_system_data_sites"]:
            sites[site] = reports[0]
    return sites,len(source)


def decode(path, centres, gaps):
    n = len(centres)
    walk = [Q(0),*map(Q,path),Q(0)]
    need(len(walk) == n+1 and all(abs(b-a) <= 1 for a,b in pairwise(walk)), "nonnegative paired weights with uniform pooled mixture")
    weights = [(1+b-a)/n for a,b in pairwise(walk)]
    other = [Q(2,n)-x for x in weights]
    average_offset = sum(x*t for x,t in zip(weights,centres,strict=True))-sum(centres)/n
    displacement = sum(g*abs(x) for g,x in zip(gaps,walk[1:-1],strict=True))/n
    return weights,other,average_offset,displacement


def lattice_cells(centres, gaps):
    n = len(centres)
    # Enumerate site A's integral bin masses. The other site receives each
    # bin's remaining mass, so the two sites have the same total mass.
    cases = []
    for masses in product(range(3),repeat=n):
        if sum(masses) == n:
            prefix = tuple(accumulate(m-1 for m in masses))[:-1]
            cases.append((prefix,decode(prefix,centres,gaps)))
    orthants = [[i for i,(p,_) in enumerate(cases) if all(x*s >= 0 for x,s in zip(p,signs,strict=True))]
                for signs in product((1,-1),repeat=n-1)]
    return [data for _,data in cases],orthants


def disparity(weights, other, first, second):
    return sum(a*x-b*y for a,b,x,y in zip(weights,other,first,second,strict=True))


def support(values, offsets, orthants, lower, equal_mean):
    if not equal_mean:
        need(min(values) >= lower, "literal support on all lattice vertices")
        return len(values)
    checked = 0
    for group in orthants:
        a = b = None
        for i in group:
            margin, moment = lower-values[i], offsets[i]
            if moment > 0:
                bound = margin/moment
                a = max(a,bound) if a is not None else bound
            elif moment < 0:
                bound = margin/moment
                b = min(b,bound) if b is not None else bound
            else:
                need(margin <= 0, "literal support at a same-mean lattice vertex")
        need(a is None or b is None or a <= b, "a supporting mean multiplier exists in this sign region")
        checked += len(group)
    return checked


def certify(card, geometry, centres, gaps, first, second, equal_mean, counts):
    cases,orthants = geometry
    values = [disparity(a,b,first,second) for a,b,_,_ in cases]
    costs = [cost for _,_,_,cost in cases]
    offsets = [offset for _,_,offset,_ in cases]
    minimum = Q(card["minimum_contrast"])
    a,b,offset,_ = decode(card["minimum_contrast_path"],centres,gaps)
    need((not equal_mean or offset == 0) and disparity(a,b,first,second) == minimum
         and card["strict_reverse_possible"] == (minimum < 0), "attaining minimum and strict reversal condition")
    counts["support_vertex_checks"] += support(values,offsets,orthants,minimum,equal_mean)
    if card["radius_F"] is None:
        need(minimum > 0, "tie excluded at every admitted shift")
        counts["unreachable_ties"] += 1
        return
    cost, price = Q(card["radius_F"]), Q(card["shadow_cost_F_per_fraction"])
    a,b,offset,walk_cost = decode(card["tie_path"],centres,gaps)
    need(minimum <= 0 and cost > 0 and price > 0 and cost == walk_cost
         and (not equal_mean or not offset) and disparity(a,b,first,second) == 0, "exact attaining paired tie and transport cost")
    prices = [c+price*x for c,x in zip(costs,values,strict=True)]
    counts["support_vertex_checks"] += support(prices,offsets,orthants,cost,equal_mean)
    counts["ties_and_duals_checked"] += 1


def audit(plan, weather, rest, base, previous, result, marker):
    need(all(result[k] == v for k,v in marker.items()), "same paired mismatch result")
    labels = weather["common_bins_F"]
    centres = [Q(int(b)+int(a),2) for a,b in (label.split("_") for label in labels)]
    need(labels == result["matched_bins_F"] and list(map(Q,result["centres_F"])) == centres, "literal bin midpoints")
    gaps = [b-a for a,b in pairwise(centres)]
    geometry = lattice_cells(centres,gaps)
    sites, source_count = reference_sites(weather,rest,base)
    counts = Counter(literal_sites_checked=source_count,lattice_paths=len(geometry[0]),sign_regions=len(geometry[1]))
    for (a,b), old, row in zip(combinations(sorted(sites),2),previous["pairs"],result["pairs"],strict=True):
        need([a,b] == old["sites"] == row["sites"], "complete ordered site pairs")
        same = [sum(x[i]-y[1-i] for x,y in zip(sites[a],sites[b],strict=True)) for i in (0,1)]
        sign = 1 if same[0] > 0 else -1 if same[1] < 0 else 0
        h,l = (a,b) if sign > 0 else (b,a)
        need(sign != 0 and sign == old["equal_bin_sign"] and h == row["higher_runtime_at_uniform"], "same orientation at equal bins")
        for arm in plan["arms"]:
            for name,side in (("possible",0),("rounding_robust",1)):
                first,second = [x[side] for x in sites[h]],[x[1-side] for x in sites[l]]
                equal = arm == "pooled_uniform_equal_mean"
                certify(row["arms"][arm][name],geometry,centres,gaps,first,second,equal,counts)
        counts["site_pairs_checked"] += 1
    need(counts["site_pairs_checked"] == 55 and result["shared_weather_summary_by_budget_F"] == previous["summary_by_budget_F"]
         and result["summary_by_per_site_budget_F"] == summarize(result["pairs"],plan["arms"],plan["per_site_budget_F"]),
         "complete cohort and comparison with pinned shared-weather output")
    return {"status":"PASS","counts":counts}
