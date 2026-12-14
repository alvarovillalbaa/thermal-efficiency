"""Digitize Figure 41 and bound its contribution to the Table 11 accounting."""

import argparse
from collections import Counter
from fractions import Fraction as Q
import gzip
from itertools import combinations, pairwise
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
PARENT = HERE.with_name("nrel-auxiliary-energy-share-v1")
RECEIPT = OWNER / "docs/results/2026/12-03/nrel-auxiliary-energy-share-verification.json"
FREEZE = HERE / "freeze.json"
STUDY = HERE / "results/study.json"
PANELS = HERE / "figure41-panels.ppm.gz"

sys.path.insert(0,str(PARENT))
import run_energy_share as parent
from run_energy_share import band, claim, digest, encode, need, ordering, read


def bind():
    plan = read(HERE / "protocol.json")
    receipt = read(RECEIPT)
    pin = plan["parent_verification_sha256"]
    need(pin == digest(RECEIPT) and receipt["exact_replay"] and receipt["gitless"]
         and receipt["status"] == receipt["independent_audit"]["status"] == "PASS","accepted reported heating comparison")
    files = receipt["files_sha256"] | {str(RECEIPT.relative_to(OWNER)):pin}
    for path,want in files.items():
        src = OWNER / path
        need(src.resolve() == src and src.is_relative_to(OWNER) and digest(src) == want,"confined verified parent bytes")
    old, roster, _, method = parent.bind()
    result = PARENT / "results/study.json"
    need(read(parent.FREEZE) == method and digest(parent.FREEZE) == receipt["freeze_sha256"]
         and digest(result) == receipt["study_sha256"],"same frozen table study")
    names = ("README.md","protocol.json","figure41-panels.ppm.gz","run_figure41.py","audit_figure41.py")
    freeze = {"study":plan["study"],"source_sha256":files,"files_sha256":{n:digest(HERE/n) for n in names}}
    return plan,old,roster,read(result),freeze


def runs(indices):
    output = []
    for i in indices:
        if not output or i != output[-1][-1]+1:
            output.append([])
        output[-1].append(i)
    return output


def extract(frame,plan):
    width,height,pixels = frame
    dark = plan["axis_dark_threshold"]
    left,right = plan["axis_scan_columns"]
    level = plan["axis_minimum_dark_pixels"]
    color_margin = plan["colour_channel_margin"]

    def pixel(x,y):
        i = 3*(width*y+x)
        return pixels[i:i+3]

    axes = runs(y for y in range(height) if sum(max(pixel(x,y))<dark for x in range(left,right))>level)
    need(len(axes) == 2 and all(1<=len(r)<=2 for r in axes),"two horizontal axis strokes")
    high,low = axes
    tick_marks = runs(x for x in range(left,right) if max(pixel(x,low[-1]+3))<dark)
    edges = plan["temperature_bin_edges_f"]
    need(len(tick_marks) == len(edges) and all(1<=len(r)<=2 for r in tick_marks),"displayed five-degree tick marks")
    ticks = [Q(t[0]+t[-1],2) for t in tick_marks]
    span = Q(low[0]+low[-1]-high[0]-high[-1],2)
    bars = []
    radius = plan["centre_column_radius"]
    for x0,x1 in pairwise(ticks):
        xmid = round((x0+x1)/2)
        blue,orange = set(),set()
        for x in range(xmid-radius,xmid+radius+1):
            for y in range(high[-1]+1,low[0]):
                r,_,b = pixel(x,y)
                if b-r > color_margin:
                    blue.add(y)
                elif r-b > color_margin:
                    orange.add(y)
        need(not (blue and orange) or max(orange) < min(blue),"orange and blue stacked in published order")
        for color in (blue,orange):
            if color:
                need(min(color)>high[-1]+1,"bar clear of upper axis")
                need(max(color)-min(color)+1-len(color)<=2,"bounded interruption in vertical color span")
        bars.append([max(r)-min(r)+1 if r else 0 for r in (blue,orange)])
    return {"axis_span_px":span,"x_tick_centres_px":ticks,"blue_orange_span_px_by_bin":bars}


def framed_data(plan):
    with gzip.open(PANELS,"rb") as stream:
        frames = []
        for site,_ in plan["panels_pdf_objects"]:
            need(stream.readline()==b"P6\n","native binary RGB panel")
            w,h = map(int,stream.readline().split())
            need((w,h)==(440,386 if site==8 else 398) and stream.readline()==b"255\n","native panel dimensions")
            pixels = stream.read(w*h*3)
            need(len(pixels)==w*h*3,"complete pixel payload")
            frames.append((w,h,pixels))
        need(stream.read(1)==b"","only registered panels")
    return frames


def from_spans(spans, span, top, radius, axis_radius):
    return [top*sum(max(0,r-radius) for r in spans)/(span+axis_radius),
            top*sum(r+radius for r in spans)/(span-axis_radius)]


def site_case(plan, old, source, geom, pixel_error):
    site = int(source["site"])
    top = plan["axis_top_kwh_site_8"] if site==8 else plan["axis_top_kwh_default"]
    axis = geom["axis_span_px"]
    axis_error = plan["axis_span_allowance_pixels"]
    blue,orange = zip(*geom["blue_orange_span_px_by_bin"],strict=True)
    H,S = (from_spans(seq,axis,top,pixel_error,axis_error) for seq in (blue,orange))
    c,a,d = (band(source[k],old["energy_print_halfwidth_kWh"]) for k in ("compressor_kWh","auxiliary_kWh","defrost_kWh"))
    visible_fraction = [S[0]/(S[0]+H[1]), S[1]/(S[1]+H[0])]
    need(S[0]<=d[1],"plotted resistance lower bound fits the reverse-cycle electricity ledger")
    lower = (a[0]+S[0])/(c[1]+a[0]+d[1])
    upper = (a[1]+d[1])/(c[0]+a[1]+d[1])
    coverage = "figure_below_table" if H[1]<a[0] else "figure_above_table" if a[1]<H[0] else "overlap"
    return {"plotted_heating_kWh":H,"plotted_defrost_resistance_kWh":S,"plotted_defrost_share_of_resistance":visible_fraction,
            "table_heating_comparison":coverage,"minimum_heating_gap_kWh":max(Q(0),a[0]-H[1],H[0]-a[1]),
            "reported_reverse_cycle_resistance_fraction_lower":S[0]/d[1],
            "conditional_resistance_share_of_reported_categories":[lower,upper]}


def build(plan,old,roster,previous,marker):
    source = {int(r["site"]):r for r in roster}
    prior = {tuple(p["sites"]):p for p in previous["pairwise"]}
    panels = {}
    for (site,obj),frame in zip(plan["panels_pdf_objects"],framed_data(plan),strict=True):
        geometry = extract(frame,plan)
        cases = {str(error):site_case(plan,old,source[site],geometry,error) for error in plan["bar_span_allowance_pixels"]}
        panels[str(site)] = {"pdf_image_object":obj,**geometry,"cases":cases}
    pairs, counts = [],Counter()
    for l,r in combinations(panels,2):
        key = int(l),int(r)
        before = prior[key]["expanded"]["energy_only"]["strict_order"]
        time = prior[key]["runtime_order"]
        orders = {}
        for error in plan["bar_span_allowance_pixels"]:
            card = str(error)
            a,b = (panels[k]["cases"][card]["conditional_resistance_share_of_reported_categories"] for k in (l,r))
            direction = ordering(a,b)
            need(before == 0 or direction == before,"new lower evidence cannot reverse a prior robust order")
            orders[card] = direction
            counts[f"{card}:strict_pairs"] += direction!=0
            counts[f"{card}:strict_runtime_reversals"] += time*direction == -1
        pairs.append({"sites":key,"inherited_runtime_order":time,"prior_strict_share_order":before,"conditional_orders":orders})
    need(len(pairs)==plan["expected_pairs"] and len(panels)==len(previous["sites"])-1,"same all-electric comparison roster")
    return marker | {"panels":panels,"pairwise":pairs,"counts":dict(counts)}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action",choices=("seal","capture","replay","audit"))
    cli.add_argument("--freeze-sha256")
    cli.add_argument("--study-sha256")
    args = cli.parse_args()
    *inputs, method = bind()
    if args.action == "seal":
        need(not STUDY.parent.exists(),"fresh Figure 41 study")
        claim(FREEZE,method)
        print(digest(FREEZE))
        return
    need(read(FREEZE)==method and digest(FREEZE)==args.freeze_sha256,"pinned Figure 41 method")
    marker = {"study":method["study"],"freeze_sha256":args.freeze_sha256}
    first = STUDY.with_name("first-attempt.json")
    if args.action == "capture":
        STUDY.parent.mkdir()
        claim(first,marker)
        claim(STUDY,build(*inputs,marker))
        print(digest(STUDY))
        return
    need(read(first)==marker and digest(STUDY)==args.study_sha256,"pinned Figure 41 result")
    if args.action == "replay":
        need(encode(build(*inputs,marker))==STUDY.read_bytes(),"byte-identical Figure 41 replay")
        print(args.study_sha256)
    else:
        from audit_figure41 import audit
        sys.stdout.buffer.write(encode(audit(*inputs,read(STUDY),marker) | {"study_sha256":args.study_sha256}))


if __name__ == "__main__":
    main()
