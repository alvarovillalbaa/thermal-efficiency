"""Rebuild each energy share using explicit three-variable polytope vertices."""

from collections import Counter
import csv
from fractions import Fraction as Q
from itertools import combinations

from run_energy_share import PARENT, need


def solve(rows):
    a = [list(map(Q,v)) for v in rows]
    for i in range(3):
        pivot = next((j for j in range(i,3) if a[j][i]),None)
        if pivot is None:
            return None
        a[pivot],a[i] = a[i],a[pivot]
        a[i] = [v/a[i][i] for v in a[i]]
        for j in range(3):
            if j != i:
                a[j] = [v-a[j][i]*w for v,w in zip(a[j],a[i],strict=True)]
    return tuple(v[-1] for v in a)


def allowed(rules, point):
    return all(sum(v*w for v,w in zip(row[:3],point,strict=True)) <= row[3] for row in rules)


def vertices(rules):
    for rows in combinations(rules,3):
        v = solve(rows)
        if v is not None and allowed(rules,v):
            yield v


def difference(a,b):
    x,y = map(Q,a)
    u,v = map(Q,b)
    return x-v,y-u


def audit(plan, roster, extra, saved, marker):
    need(all(saved[k] == v for k,v in marker.items()),"same frozen identity")
    with (PARENT/"metric-rows.csv").open(newline="") as file:
        table = {row["metric"]:{int(k):Q(v) for k,v in row.items() if k != "metric" and v}
                 for row in csv.DictReader(file,strict=True)}
    po = Q(plan["percentage_print_halfwidth_points"])
    en = Q(plan["energy_print_halfwidth_kWh"])
    tm = Q(plan["hours_print_halfwidth"])
    pw = Q(plan["post_defrost_power_print_halfwidth_kW"])
    cols = ("compressor_kWh","auxiliary_kWh","defrost_kWh")
    by_site = {}
    counts = Counter()
    for source,context,record in zip(roster,extra,saved["sites"],strict=True):
        site = int(context["site"])
        need(record["site"] == site == int(source["site"]),"same complete source sites")
        on = Q(context["auxiliary_on_pct_printed"])
        need([v*100 for v in map(Q,record["reported_auxiliary_on_fraction"])] == [on-po,on+po],"literal auxiliary time uncertainty")
        if site == plan["gas_site"]:
            need(record["status"] == "unmetered_gas" and site not in table["auxiliary_kWh"],"unmetered gas site retained")
            continue
        need(record["status"] == "all_electric", "same electrical study roster")
        c,a,d = (table[n][site] for n in cols)
        hours = table["hours"][site]
        rated = Q(context["nominal_electric_aux_kW"])
        need(rated == Q(record["rated_auxiliary_kW"]),"nominal capacity provenance")
        h = Q(context["post_defrost_mean_kW"])
        need(list(map(Q,record["post_defrost_mean_power_kW"])) == [h-pw,h+pw] and
             record["post_defrost_exceeds_nominal_even_with_rounding"] == (h-rated>pw),"literal post-defrost comparison")
        need(list(map(Q,record["heating_only_mean_auxiliary_kW_if_on_time_excludes_defrost"])) == [
            (a-en)*100/((hours+tm)*(on+po)), (a+en)*100/((hours-tm)*(on-po))], "exact implied mean auxiliary kW")
        heating = [(a-en)/(c+a),(a+en)/(c+a)]
        need(list(map(Q,record["heating_only_share"])) == heating,"reported heating electricity share")
        season = rated*(hours+tm)/100
        dc = season*(table["defrost_time_pct"][site]+po)
        total = season*(on+po)
        need(set(record["boundaries"]) == set(plan["boundaries"]),"three registered accounting envelopes")
        for style,b in record["boundaries"].items():
            rules = [(-1,0,0,en-a),(1,0,0,a+en),(0,-1,0,en-d),(0,1,0,d+en),(0,0,-1,Q(0)),(0,-1,1,Q(0))]
            if style != "energy_only":
                rules += [(1,0,0,total),(0,0,1,dc)]
                if style == "rated_shared_runtime":
                    rules += [(1,0,1,total)]
            box = list(vertices(rules))
            lower = min((x+z)/(c+en+x+y) for x,y,z in box)
            higher = max((x+z)/(c-en+x+y) for x,y,z in box)
            need([lower,higher] == list(map(Q,b["share"])) and
                 [min(v[2] for v in box),max(v[2] for v in box)] == list(map(Q,b["reverse_cycle_resistance_kWh"])),
                 "sharp resistance electricity bounds from original constraints")
            cc,x,y,z = map(Q,b["maximum_share_witness_kWh"])
            need(cc == c-en and allowed(rules,(x,y,z)) and (x+z)/(cc+x+y) == higher,"exact upper share witness")
            counts["verified_site_boundary_envelopes"] += 1
            counts["verified_polytope_vertices"] += len(set(box))
        by_site[site] = record
    keys = list(combinations(by_site,2))
    need(len(keys) == plan["expected_electric_pairs"],"same nominally electric site pairs")
    recalculated = Counter()
    for (a,b),card in zip(keys,saved["pairwise"],strict=True):
        left,right = by_site[a],by_site[b]
        need([a,b] == card["sites"],"same pair identities")
        def exact_sign(bounds):
            return int(bounds[0]>0)-int(bounds[1]<0)
        t = exact_sign(difference(left["reported_auxiliary_on_fraction"],right["reported_auxiliary_on_fraction"]))
        h = exact_sign(difference(left["heating_only_share"],right["heating_only_share"]))
        need((t,h) == (card["runtime_order"],card["heating_share_order"]),"exact runtime and energy-share ordering")
        recalculated["strict_time_to_heating_share_reversals"] += t*h == -1
        recalculated["overlapping_runtime_pairs"] += t == 0
        for style,expected in card["expanded"].items():
            lo,hi = difference(left["boundaries"][style]["share"],right["boundaries"][style]["share"])
            z = exact_sign((lo,hi))
            reverse = h>0 and lo<0 or h<0 and hi>0
            need(z == expected["strict_order"] and reverse == expected["can_reverse_heating_share_order"],"literal pair interval comparison")
            recalculated[f"{style}:strict_pairs"] += z != 0
            recalculated[f"{style}:can_reverse_heating_share"] += reverse
            recalculated[f"{style}:robust_runtime_reversal"] += z*t == -1
    need(dict(recalculated) == saved["counts"],"same pair aggregates")
    return {"status":"PASS","electric_pairs":len(keys),**counts}
