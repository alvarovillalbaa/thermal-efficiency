"""Test whether the extra warm bin can account for the Table 11 residual."""

import argparse
from fractions import Fraction as Q
import gzip
from itertools import pairwise
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
PARENT = HERE.with_name("nrel-figure41-resistance-v1")
RECEIPT = OWNER / "docs/results/2026/12-03/nrel-figure41-resistance-verification.json"
PANELS = HERE / "figure38-panels.ppm.gz"
FREEZE = HERE / "freeze.json"
STUDY = HERE / "results/study.json"

sys.path.insert(0,str(PARENT))
import run_figure41 as figure
from run_figure41 import band, claim, digest, encode, from_spans, need, read, runs


def bind():
    plan = read(HERE / "protocol.json")
    receipt = read(RECEIPT)
    pin = plan["parent_verification_sha256"]
    need(pin == digest(RECEIPT) and receipt["exact_replay"] and receipt["gitless"]
         and receipt["status"] == receipt["independent_audit"]["status"] == "PASS","accepted watt-hour digitization")
    paths = receipt["files_sha256"] | {str(RECEIPT.relative_to(OWNER)):pin}
    for path,want in paths.items():
        src = OWNER / path
        need(src.resolve() == src and src.is_relative_to(OWNER) and digest(src) == want,"confined source input")
    pictured,table,roster,earlier,method = figure.bind()
    need(read(figure.FREEZE)==method and digest(figure.FREEZE)==receipt["freeze_sha256"]
         and digest(figure.STUDY)==receipt["study_sha256"] and plan["report_sha256"]==pictured["report_sha256"],
         "same PDF and same Figure 41 outcome")
    _,_,ratings,_ = figure.parent.bind()
    names = ("README.md","protocol.json","figure38-panels.ppm.gz","run_warm_bin.py","audit_warm_bin.py")
    freeze = {"study":plan["study"],"source_sha256":paths,"files_sha256":{n:digest(HERE/n) for n in names}}
    return plan,pictured,table,roster,ratings,read(figure.STUDY),freeze


def panels(plan):
    with gzip.open(PANELS,"rb") as stream:
        for site,obj in plan["plot_object_ids"]:
            need(stream.readline()==b"P6\n" and stream.readline()==b"528 442\n"
                 and stream.readline()==b"255\n","native figure dimensions")
            data = stream.read(528*442*3)
            need(len(data)==528*442*3,"full native panel")
            yield site,obj,data
        need(stream.read(1)==b"","only two registered panels")


def digitize(data,plan):
    def pixel(x,y):
        i = 3*(528*y+x)
        return data[i:i+3]

    left,right = plan["axis_scan_columns"]
    dark = plan["axis_dark_threshold"]
    top,bottom = runs(y for y in range(442)
                      if sum(max(pixel(x,y))<dark for x in range(left,right))>plan["axis_minimum_dark_pixels"])
    need(len(top)==len(bottom)==2,"two dark axes")
    ticks = runs(x for x in range(left,right) if max(pixel(x,bottom[-1]+3))<dark)
    need(len(ticks)==len(plan["temperature_bin_edges_f"]),"same displayed bins")
    centers = [Q(t[0]+t[-1],2) for t in ticks]
    spans = []
    tolerance = plan["aux_colour_tolerance"]
    palette = plan["aux_heat_rgb"]
    radius = plan["centre_column_radius"]
    for a,b in pairwise(centers):
        xmid = round((a+b)/2)
        visible = set()
        for x in range(xmid-radius,xmid+radius+1):
            for y in range(top[-1]+1,bottom[0]):
                rgb = pixel(x,y)
                if any(max(abs(c-v) for c,v in zip(rgb,ref,strict=True))<=tolerance for ref in palette):
                    visible.add(y)
        span = max(visible)-min(visible)+1 if visible else 0
        need(span-len(visible)<=2,"the two resistance modes form a contiguous band")
        spans.append(span)
    return {"axis_span_px":Q(bottom[0]+bottom[-1]-top[0]-top[-1],2),
            "tick_centres_px":centers,"auxiliary_span_px":spans}


def fill(lower,upper,remaining):
    result = []
    for a,b in zip(lower,upper,strict=True):
        used = min(remaining,b-a)
        result.append(a+used)
        remaining -= used
    need(not remaining,"feasible allocation")
    return result


def cap_minimum(energy,durations,total):
    maximum_time = [p[1] for p in durations]
    cap = max(lo/t for (lo,_),t in zip(energy,maximum_time,strict=True))
    slopes = [hi/t for (_,hi),t in zip(energy,maximum_time,strict=True)]
    for end in sorted({p for p in slopes if p>cap}):
        capacity = sum(t*min(cap,p) for t,p in zip(maximum_time,slopes,strict=True))
        if capacity >= total[0]:
            return cap
        slope = sum(t for t,p in zip(maximum_time,slopes,strict=True) if p>cap)
        root = cap+(total[0]-capacity)/slope
        if root<=end:
            return root
        cap = end
    need(sum(hi for lo,hi in energy)>=total[0],"table energy can fit without a cap")
    return cap


def compatible(energy,durations,total,P,target_time):
    lower_energy = [lo for lo,_ in energy]
    needed = max(sum(lower_energy),total[0])
    upper_time = [hi for _,hi in durations]
    base = [max(lo,e/P) for (lo,_),e in zip(durations,lower_energy,strict=True)]
    if any(t>hi for t,hi in zip(base,upper_time,strict=True)):
        return {"status":"bin_power_conflict"}
    if sum(base)>target_time[1] or sum(upper_time)<target_time[0]:
        return {"status":"total_runtime_conflict"}
    productive = [max(t,min(u,h/P)) for t,u,(_,h) in zip(base,upper_time,energy,strict=True)]
    extra = min(target_time[1]-sum(base),sum(productive)-sum(base))
    selected = fill(base,productive,extra)
    if sum(selected)<target_time[0]:
        selected = fill(selected,upper_time,target_time[0]-sum(selected))
    ceiling = [min(hi,P*t) for (_,hi),t in zip(energy,selected,strict=True)]
    if sum(ceiling)<needed:
        return {"status":"total_energy_conflict","maximum_possible_kWh":sum(ceiling)}
    example = fill(lower_energy,ceiling,needed-sum(lower_energy))
    return {"status":"compatible","runtime_h":selected,"heating_energy_kWh":example}


def build(plan,earlier,table,source,ratings,figure_result,marker):
    roster = {int(r["site"]):r for r in source}
    rates = {int(r["site"]):r for r in ratings}
    output = {}
    need(plan["temperature_bin_edges_f"][:-1]==earlier["temperature_bin_edges_f"],"same visible temperature window")
    for site,obj,image in panels(plan):
        geometry = digitize(image,plan)
        energy_card = figure_result["panels"][str(site)]
        row,rating = roster[site],rates[site]
        P = Q(rating["nominal_electric_aux_kW"])
        total = band(row["auxiliary_kWh"],table["energy_print_halfwidth_kWh"])
        h = band(row["hours"],table["hours_print_halfwidth"])
        share = band(rating["auxiliary_on_pct_printed"],table["percentage_print_halfwidth_points"])
        reported_time = [h[0]*share[0]/100,h[1]*share[1]/100]
        cases = {}
        for error in plan["bar_span_allowance_pixels"]:
            e = str(error)
            all_time = [from_spans([s],geometry["axis_span_px"],plan["axis_top_hours"],error,plan["axis_span_allowance_pixels"])
                        for s in geometry["auxiliary_span_px"]]
            scale = earlier["axis_top_kwh_site_8"] if site==8 else earlier["axis_top_kwh_default"]
            visible_energy = [from_spans([b],Q(energy_card["axis_span_px"]),scale,error,earlier["axis_span_allowance_pixels"])
                              for b,o in energy_card["blue_orange_span_px_by_bin"]]
            H = [sum(col) for col in zip(*visible_energy,strict=True)]
            need(H==list(map(Q,energy_card["cases"][e]["plotted_heating_kWh"])),"same plotted energy interval")
            warm_residual = [max(Q(0),total[0]-H[1]),total[1]-H[0]]
            warm_time = all_time[-1]
            energy = [*visible_energy,[Q(0),total[1]]]
            need(sum(lo for lo,_ in energy)<=total[1],"table interval covers at least the minimum visible energy")
            unrestricted = Q(0),sum(t[1] for t in all_time)
            cases[e] = {"plotted_runtime_h":all_time,"assigned_warm_energy_kWh":warm_residual,
                        "warm_only_power_cap_lower_kW":warm_residual[0]/warm_time[1],
                        "minimum_common_ceiling_kW":cap_minimum(energy,all_time,total),
                        "at_nominal_cap":compatible(energy,all_time,total,P,unrestricted),
                        "at_nominal_cap_and_reported_runtime":compatible(energy,all_time,total,P,reported_time)}
        output[str(site)] = {"pdf_image_object":obj,**geometry,"nominal_cap_kW":P,
                             "Table_11_runtime_h":reported_time,"Table_11_heating_energy_kWh":total,"cases":cases}
    need([int(k) for k in output]==plan["site_roster"],"registered comparison roster")
    return marker | {"sites":output}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action",choices=("seal","capture","replay","audit"))
    cli.add_argument("--freeze-sha256")
    cli.add_argument("--study-sha256")
    args = cli.parse_args()
    *inputs, method = bind()
    if args.action == "seal":
        need(not STUDY.parent.exists(),"fresh warm-bin study")
        claim(FREEZE,method)
        print(digest(FREEZE))
        return
    need(read(FREEZE)==method and digest(FREEZE)==args.freeze_sha256,"pinned warm-bin method")
    marker = {"study":method["study"],"freeze_sha256":args.freeze_sha256}
    first = STUDY.with_name("first-attempt.json")
    if args.action == "capture":
        STUDY.parent.mkdir()
        claim(first,marker)
        claim(STUDY,build(*inputs,marker))
        print(digest(STUDY))
        return
    need(read(first)==marker and digest(STUDY)==args.study_sha256,"pinned warm-bin result")
    if args.action == "replay":
        need(encode(build(*inputs,marker))==STUDY.read_bytes(),"byte-identical warm-bin replay")
        print(args.study_sha256)
    else:
        from audit_warm_bin import audit
        sys.stdout.buffer.write(encode(audit(*inputs,read(STUDY),marker) | {"study_sha256":args.study_sha256}))


if __name__ == "__main__":
    main()
