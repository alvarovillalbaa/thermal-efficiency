"""Reconstruct plotted spans and exhaust feasible electrical allocation corners."""

from collections import Counter
from fractions import Fraction as Q
import gzip
from itertools import combinations, groupby, pairwise, product

from run_figure41 import PANELS, need


def adjacent(seq):
    return [tuple(n for _,n in g) for k,g in groupby(enumerate(seq),key=lambda p:p[1]-p[0])]


def corners(source,energy_error,visible_lower):
    c,a,d = ((Q(source[k])-energy_error,Q(source[k])+energy_error)
             for k in ("compressor_kWh","auxiliary_kWh","defrost_kWh"))
    lo,hi = d
    need(visible_lower<=hi,"nonempty reported defrost allocation")
    values = [(strip+s)/(comp+strip+t)
              for comp,strip,t in product(c,a,(max(lo,visible_lower),hi)) for s in (visible_lower,t)]
    return [min(values),max(values)],(a,d)


def verify_panel(plan,site,obj,width,height,rgb,source,energy_error,record):
    stride = 3*width
    rows = [rgb[pos:pos+stride] for pos in range(0,len(rgb),stride)]
    dark = plan["axis_dark_threshold"]
    start,end = plan["axis_scan_columns"]
    black_rows = []
    for y,row in enumerate(rows):
        hits = [x for x in range(start,end) if all(channel<dark for channel in row[3*x:3*x+3])]
        if any(len(part)>plan["axis_minimum_dark_pixels"] for part in adjacent(hits)):
            black_rows.append(y)
    top,bottom = adjacent(black_rows)
    scale_px = (Q(sum(bottom),len(bottom))-Q(sum(top),len(top)))
    need(record["pdf_image_object"]==obj and Q(record["axis_span_px"])==scale_px,"independent axis spans and source object")
    ticks = rows[bottom[-1]+3]
    marks = adjacent([x for x in range(start,end) if all(v<dark for v in ticks[x*3:x*3+3])])
    tick_centers = [Q(sum(mark),len(mark)) for mark in marks]
    need(len(tick_centers)==len(plan["temperature_bin_edges_f"]) and list(map(Q,record["x_tick_centres_px"]))==tick_centers,
         "independently detected temperature axes")
    centers = [round((a+b)/2) for a,b in pairwise(tick_centers)]
    radius = plan["centre_column_radius"]
    threshold = plan["colour_channel_margin"]
    matches = [[[],[]] for _ in centers]
    for y in range(top[-1]+1,bottom[0]):
        row = rows[y]
        for i,col in enumerate(centers):
            chroma = [row[3*x+2]-row[3*x] for x in range(col-radius,col+radius+1)]
            if max(chroma)>threshold:
                matches[i][0].append(y)
            if min(chroma)<-threshold:
                matches[i][1].append(y)
    spans = [[max(ys)-min(ys)+1 if ys else 0 for ys in pair] for pair in matches]
    need(spans==record["blue_orange_span_px_by_bin"],"independent rowwise bar geometry")
    top_energy = plan["axis_top_kwh_site_8"] if site==8 else plan["axis_top_kwh_default"]
    uncertainty = plan["axis_span_allowance_pixels"]
    factor = top_energy/(scale_px+uncertainty),top_energy/(scale_px-uncertainty)
    outputs = {}
    need(set(record["cases"])=={str(n) for n in plan["bar_span_allowance_pixels"]},"registered raster sensitivities")
    for card,value in record["cases"].items():
        err = int(card)
        energy = []
        for heights in zip(*spans,strict=True):
            energy.append([sum(max(0,h-err)*factor[0] for h in heights),sum((h+err)*factor[1] for h in heights)])
        h,s = energy
        share,(a,d) = corners(source,energy_error,s[0])
        gap = max(h[0]-a[1],a[0]-h[1],Q(0))
        category = "figure_below_table" if h[1]<a[0] else "figure_above_table" if h[0]>a[1] else "overlap"
        bands = {"plotted_heating_kWh":h,"plotted_defrost_resistance_kWh":s,
                 "plotted_defrost_share_of_resistance":[s[0]/(s[0]+h[1]),s[1]/(s[1]+h[0])],
                 "conditional_resistance_share_of_reported_categories":share}
        need(all(list(map(Q,value[k]))==v for k,v in bands.items())
             and Q(value["reported_reverse_cycle_resistance_fraction_lower"])==s[0]/d[1]
             and Q(value["minimum_heating_gap_kWh"])==gap and value["table_heating_comparison"]==category,
             "independent exact pixel and electricity intervals")
        outputs[card] = share
    return outputs


def audit(plan,old,roster,previous,result,marker):
    need(all(result[k]==v for k,v in marker.items()),"literal frozen identity")
    source = {int(row["site"]):row for row in roster}
    old_pairs = {tuple(p["sites"]):p for p in previous["pairwise"]}
    declared = plan["panels_pdf_objects"]
    need(set(result["panels"])=={str(s) for s,_ in declared},"complete all-electric figure panels")
    data = gzip.decompress(PANELS.read_bytes())
    offset,shares = 0,{}
    for site,obj in declared:
        ends = []
        for _ in range(3):
            ends.append(data.index(b"\n",offset)+1)
            offset = ends[-1]
        need(data[ends[0]-3:ends[0]]==b"P6\n" and data[ends[1]:ends[2]]==b"255\n","native PPM headers")
        w,h = map(int,data[ends[0]:ends[1]].split())
        stop = offset+3*w*h
        shares[site] = verify_panel(plan,site,obj,w,h,data[offset:stop],source[site],Q(old["energy_print_halfwidth_kWh"]),
                                   result["panels"][str(site)])
        offset = stop
    need(offset==len(data),"full figure payload consumed")
    counts = Counter()
    for sites,row in zip(combinations(shares,2),result["pairwise"],strict=True):
        l,r = sites
        prior = old_pairs[sites]
        t = prior["runtime_order"]
        b = prior["expanded"]["energy_only"]["strict_order"]
        need(row["sites"]==list(sites) and row["inherited_runtime_order"]==t and row["prior_strict_share_order"]==b,
             "same prior pair hierarchy")
        for card,a in shares[l].items():
            other = shares[r][card]
            direction = int(a[0]>other[1])-int(a[1]<other[0])
            need(row["conditional_orders"][card]==direction and (b==0 or direction==b),"exact pair order")
            counts[f"{card}:strict_pairs"] += direction!=0
            counts[f"{card}:strict_runtime_reversals"] += direction*t==-1
    need(dict(counts)==result["counts"] and len(result["pairwise"])==plan["expected_pairs"],"complete strict order census")
    return {"status":"PASS","native_panels":len(declared),"bin_censuses":len(declared)*(len(plan["temperature_bin_edges_f"])-1),
            "allocation_intervals":len(declared)*len(plan["bar_span_allowance_pixels"]),"pairs":len(result["pairwise"])}
