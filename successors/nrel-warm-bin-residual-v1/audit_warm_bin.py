"""Verify the runtime bars and independent upper and attaining energy bounds."""

from collections import Counter
from fractions import Fraction as Q
import gzip
from itertools import groupby, pairwise

from run_warm_bin import PANELS, need


def adjacent(seq):
    return [tuple(n for _,n in g) for k,g in groupby(enumerate(seq),key=lambda p:p[1]-p[0])]


def reconstruct(plane,plan):
    rows = [plane[i:i+1584] for i in range(0,len(plane),1584)]
    left,right = plan["axis_scan_columns"]
    dark = plan["axis_dark_threshold"]
    axes = []
    for y,row in enumerate(rows):
        hits = [x for x in range(left,right) if all(v<dark for v in row[x*3:x*3+3])]
        if any(len(part)>plan["axis_minimum_dark_pixels"] for part in adjacent(hits)):
            axes.append(y)
    top,base = adjacent(axes)
    ticks = rows[base[-1]+3]
    tick_groups = adjacent([x for x in range(left,right) if all(v<dark for v in ticks[x*3:x*3+3])])
    tick_centers = [Q(sum(g),len(g)) for g in tick_groups]
    centers = [round((a+b)/2) for a,b in pairwise(tick_centers)]
    radius = plan["centre_column_radius"]
    tol = plan["aux_colour_tolerance"]
    rgbs = plan["aux_heat_rgb"]
    spans = [[] for _ in centers]
    for y in range(top[-1]+1,base[0]):
        row = rows[y]
        for i,col in enumerate(centers):
            small = [row[x*3:x*3+3] for x in range(col-radius,col+radius+1)]
            if any(all(abs(a-b)<=tol for a,b in zip(pixel,color,strict=True)) for pixel in small for color in rgbs):
                spans[i].append(y)
    return (Q(sum(base),len(base))-Q(sum(top),len(top)),tick_centers,
            [max(ys)-min(ys)+1 if ys else 0 for ys in spans])


def independently_check(case,energy,runtime,total,P,time_limit):
    base = [max(h0,e0/P) for (h0,_),(e0,_) in zip(runtime,energy,strict=True)]
    if any(t>hi for t,(_,hi) in zip(base,runtime,strict=True)):
        need(case=={"status":"bin_power_conflict"},"infeasible per-bin power")
        return False
    if sum(base)>time_limit[1] or sum(hi for _,hi in runtime)<time_limit[0]:
        need(case=={"status":"total_runtime_conflict"},"infeasible joint runtime")
        return False
    idle_min = sum(max(0,t-hi/P) for t,(_,hi) in zip(base,energy,strict=True))
    isolated_max = sum(min(P*t,hi) for (_,t),(_,hi) in zip(runtime,energy,strict=True))
    max_e = min(isolated_max,P*(time_limit[1]-idle_min))
    required = max(total[0],sum(lo for lo,_ in energy))
    if max_e<required:
        need(case["status"]=="total_energy_conflict" and Q(case["maximum_possible_kWh"])==max_e,
             "independent global upper certificate")
        return False
    need(case["status"]=="compatible","feasible upper interval")
    t,e = (list(map(Q,case[k])) for k in ("runtime_h","heating_energy_kWh"))
    need(time_limit[0]<=sum(t)<=time_limit[1] and total[0]<=sum(e)<=total[1],"attained totals")
    need(all(t0<=tau<=t1 and e0<=q<=e1 and q<=P*tau
             for tau,q,(t0,t1),(e0,e1) in zip(t,e,runtime,energy,strict=True)),"attained bin energy and time allocation")
    return True


def verify_case(p,old,figure_card,case,rad,axis,spans,table_energy,P,reported_time,site):
    top = old["axis_top_kwh_site_8"] if site==8 else old["axis_top_kwh_default"]
    axis_energy = Q(figure_card["axis_span_px"])
    hbounds = [top/(axis_energy+old["axis_span_allowance_pixels"]),top/(axis_energy-old["axis_span_allowance_pixels"])]
    tbounds = [p["axis_top_hours"]/(axis+p["axis_span_allowance_pixels"]),
               p["axis_top_hours"]/(axis-p["axis_span_allowance_pixels"])]
    energy = [[max(0,b-rad)*hbounds[0],(b+rad)*hbounds[1]]
              for b,o in figure_card["blue_orange_span_px_by_bin"]]
    hours = [[max(0,t-rad)*tbounds[0],(t+rad)*tbounds[1]] for t in spans]
    need([list(map(Q,row)) for row in case["plotted_runtime_h"]]==hours,"reconstructed plotted runtime")
    energy_min,energy_max = map(sum,zip(*energy,strict=True))
    gap = [max(0,table_energy[0]-energy_max),table_energy[1]-energy_min]
    need(list(map(Q,case["assigned_warm_energy_kWh"]))==gap
         and Q(case["warm_only_power_cap_lower_kW"])==gap[0]/hours[-1][1],"warm residual and lower cap")
    energy.append([Q(0),table_energy[1]])
    min_p = Q(case["minimum_common_ceiling_kW"])
    need(min_p>0,"positive cap for nonzero electricity")
    limited = [min(hi,min_p*t) for (_,hi),(_,t) in zip(energy,hours,strict=True)]
    need(all(lo<=u for (lo,_),u in zip(energy,limited,strict=True)) and sum(limited)>=table_energy[0],
         "feasible at recorded minimum cap")
    bin_tie = any(lo==min_p*t for (lo,_),(_,t) in zip(energy,hours,strict=True))
    total_tie = sum(limited)==table_energy[0] and any(min_p*t<=hi and t>0 for (_,hi),(_,t) in zip(energy,hours,strict=True))
    need(bin_tie or total_tie,"strict reduction fails on a bin or total")
    a = independently_check(case["at_nominal_cap"],energy,hours,table_energy,P,(0,sum(t[1] for t in hours)))
    b = independently_check(case["at_nominal_cap_and_reported_runtime"],energy,hours,table_energy,P,reported_time)
    need(a==(min_p<=P),"fixed-cap proof without the reported runtime constraint")
    return a,b


def audit(plan,old,table,roster,ratings,figure_result,result,marker):
    need(all(result[k]==v for k,v in marker.items()),"literal frozen identity")
    source = {int(r["site"]):r for r in roster}
    rate = {int(r["site"]):r for r in ratings}
    data = gzip.decompress(PANELS.read_bytes())
    header = b"P6\n528 442\n255\n"
    size = 528*442*3
    need(len(data)==(len(header)+size)*len(plan["plot_object_ids"]),"registered pixel payload")
    counts = Counter()
    need(set(result["sites"])=={str(site) for site in plan["site_roster"]},"complete source cases")
    for i,(site,obj) in enumerate(plan["plot_object_ids"]):
        idx = i*(len(header)+size)
        need(data[idx:idx+len(header)]==header,"native figure image header")
        axis,ticks,spans = reconstruct(data[idx+len(header):idx+len(header)+size],plan)
        current = result["sites"][str(site)]
        need(current["pdf_image_object"]==obj and Q(current["axis_span_px"])==axis
             and list(map(Q,current["tick_centres_px"]))==ticks and current["auxiliary_span_px"]==spans
             and len(spans)==len(plan["temperature_bin_edges_f"])-1,"independent axis and bar reconstruction")
        P = Q(rate[site]["nominal_electric_aux_kW"])
        table_energy = [Q(source[site]["auxiliary_kWh"])+sign*Q(table["energy_print_halfwidth_kWh"]) for sign in (-1,1)]
        runtime = [(Q(source[site]["hours"])+sign*Q(table["hours_print_halfwidth"]))*
                   (Q(rate[site]["auxiliary_on_pct_printed"])+sign*Q(table["percentage_print_halfwidth_points"]))/100
                   for sign in (-1,1)]
        need(Q(current["nominal_cap_kW"])==P and list(map(Q,current["Table_11_heating_energy_kWh"]))==table_energy
             and list(map(Q,current["Table_11_runtime_h"]))==runtime,"same independent table quantities")
        need(set(current["cases"])=={str(n) for n in plan["bar_span_allowance_pixels"]},"complete digitization sensitivity")
        for e,c in current["cases"].items():
            a,b = verify_case(plan,old,figure_result["panels"][str(site)],c,int(e),axis,spans,table_energy,P,runtime,site)
            counts["cap_cases_compatible"] += a
            counts["matched_runtime_cases_compatible"] += b
            counts["checked_sensitivities"] += 1
        counts["validated_bin_spans"] += len(spans)
    return {"status":"PASS","verified":dict(counts),"native_panels":len(plan["plot_object_ids"])}
