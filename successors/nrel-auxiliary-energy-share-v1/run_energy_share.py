"""Bound the resistance share of published heating and reverse-cycle energy."""

import argparse
from collections import Counter
import csv
from fractions import Fraction as Q
from itertools import combinations
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
PARENT = HERE.with_name("nrel-field-cop-boundary-v1")
RECEIPT = OWNER/"docs/results/2026/12-02/nrel-field-cop-boundary-verification.json"
FREEZE = HERE/"freeze.json"
OUT = HERE/"results"

sys.path.insert(0,str(PARENT))
import run as parent
from run import digest, need, read


def encode(value):
    return (json.dumps(value,default=str,sort_keys=True,separators=(",",":"),allow_nan=False)+"\n").encode()


def claim(path, value):
    with path.open("xb") as file:
        file.write(encode(value))


def bind():
    plan = read(HERE/"protocol.json")
    proof = read(RECEIPT)
    pin = plan["field_cop_receipt_sha256"]
    need(pin == digest(RECEIPT) and proof["exact_replay"] and proof["gitless"] and
         proof["status"] == proof["independent_audit"]["status"] == "PASS", "verified parent table and outcomes")
    sources = proof["files_sha256"] | {str(RECEIPT.relative_to(OWNER)):pin}
    for path,expected in sources.items():
        src = OWNER/path
        need(src.resolve() == src and src.is_relative_to(OWNER) and digest(src) == expected, "confined verified parent bytes")
    _, roster, parent_method = parent.bind()
    result = PARENT/"results/study.json"
    need(read(parent.FREEZE) == parent_method and digest(parent.FREEZE) == proof["freeze_sha256"] and
         digest(result) == proof["study_sha256"], "same parent freeze and literal result")
    with (HERE/"source-ratings-runtime.csv").open(newline="") as file:
        extra = list(csv.DictReader(file,strict=True))
    need([int(r["site"]) for r in extra] == plan["site_roster"] == [int(r["site"]) for r in roster], "aligned site roster")
    files = ("README.md","protocol.json","source-ratings-runtime.csv","run_energy_share.py","audit_energy_share.py")
    method = {"study":plan["study"],"source_sha256":sources,"files_sha256":{n:digest(HERE/n) for n in files}}
    return plan,roster,extra,method


def band(value, width):
    return Q(value)-Q(width),Q(value)+Q(width)


def maximize_share(a, d, c, defrost_ceiling, shared):
    al,au = a
    dl,du = d
    lines = [(1,0,al),(1,0,au),(0,1,dl),(0,1,du),(0,1,defrost_ceiling)]
    if shared is not None:
        lines += [(1,0,shared-defrost_ceiling),(1,1,shared)]
    candidates = []
    for (p,q,y),(r,s,z) in combinations(lines,2):
        den = p*s-q*r
        if not den:
            continue
        x,t = (y*s-q*z)/den,(p*z-y*r)/den
        if al <= x <= au and dl <= t <= du:
            sr = min(t,defrost_ceiling) if shared is None else min(t,defrost_ceiling,shared-x)
            candidates.append(((x+sr)/(c+x+t),x,t,sr))
    need(candidates, "nonempty energy partition")
    return max(candidates)


def site_record(plan, row, extra):
    p = int(row["site"])
    fraction = Q(plan["percentage_print_halfwidth_points"])
    a_time = tuple(x/100 for x in band(extra["auxiliary_on_pct_printed"],fraction))
    if p == plan["gas_site"]:
        need(not row["auxiliary_kWh"] and not extra["nominal_electric_aux_kW"], "gas-backup fuel remains unmeasured")
        return {"site":p,"status":"unmetered_gas","reported_auxiliary_on_fraction":a_time}
    c,a,d = (band(row[k],plan["energy_print_halfwidth_kWh"]) for k in ("compressor_kWh","auxiliary_kWh","defrost_kWh"))
    hlo,hhi = band(row["hours"],plan["hours_print_halfwidth"])
    d_time = tuple(x/100 for x in band(row["defrost_time_pct"],fraction))
    rated = Q(extra["nominal_electric_aux_kW"])
    after = band(extra["post_defrost_mean_kW"],plan["post_defrost_power_print_halfwidth_kW"])
    allow = rated*hhi*a_time[1]
    dcap = rated*hhi*d_time[1]
    need(a[0] <= allow, "some heating electricity fits the rated-capacity sensitivity")
    cases = {}
    lower = a[0]/(a[0]+c[1]+d[1])
    for style in plan["boundaries"]:
        restricted = style != "energy_only"
        a_hi = min(a[1],allow) if restricted else a[1]
        share,x,t,aux = maximize_share((a[0],a_hi),d,c[0],dcap if restricted else d[1],
                                   allow if style == "rated_shared_runtime" else None)
        rmax = min(d[1],dcap) if restricted else d[1]
        if style == "rated_shared_runtime":
            rmax = min(rmax,allow-a[0])
        cases[style] = {"share":[lower,share],"reverse_cycle_resistance_kWh":[Q(0),rmax],
                        "maximum_share_witness_kWh":[c[0],x,t,aux]}
    heating_share = [a[0]/(c[1]+a[0]),a[1]/(c[0]+a[1])]
    return {"site":p,"status":"all_electric","reported_auxiliary_on_fraction":a_time,"rated_auxiliary_kW":rated,
            "heating_only_mean_auxiliary_kW_if_on_time_excludes_defrost":[a[0]/(hhi*a_time[1]),a[1]/(hlo*a_time[0])],
            "heating_only_share":heating_share,"boundaries":cases,"post_defrost_mean_power_kW":after,
            "post_defrost_exceeds_nominal_even_with_rounding":after[0] > rated}


def ordering(a,b):
    if a[1] < b[0]:
        return -1
    return 1 if b[1] < a[0] else 0


def build(plan, roster, extra, marker):
    rows = [site_record(plan,a,b) for a,b in zip(roster,extra,strict=True)]
    sites = [r for r in rows if r["status"] == "all_electric"]
    pairs = []
    counts = Counter()
    for l,r in combinations(sites,2):
        time = ordering(l["reported_auxiliary_on_fraction"],r["reported_auxiliary_on_fraction"])
        heat = ordering(l["heating_only_share"],r["heating_only_share"])
        counts["strict_time_to_heating_share_reversals"] += time*heat == -1
        counts["overlapping_runtime_pairs"] += time == 0
        rates = {}
        for style in plan["boundaries"]:
            a,b = (row["boundaries"][style]["share"] for row in (l,r))
            direction = ordering(a,b)
            reverse = bool(heat and ((a[0] < b[1]) if heat > 0 else (a[1] > b[0])))
            rates[style] = {"strict_order":direction,"can_reverse_heating_share_order":reverse}
            counts[f"{style}:strict_pairs"] += direction != 0
            counts[f"{style}:can_reverse_heating_share"] += reverse
            counts[f"{style}:robust_runtime_reversal"] += direction*time == -1
        pairs.append({"sites":[l["site"],r["site"]],"runtime_order":time,"heating_share_order":heat,"expanded":rates})
    need(len(pairs) == plan["expected_electric_pairs"],"complete all-electric pair roster")
    return marker | {"sites":rows,"pairwise":pairs,"counts":dict(counts)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action",choices=("seal","capture","replay","audit"))
    parser.add_argument("--freeze-sha256")
    parser.add_argument("--study-sha256")
    args = parser.parse_args()
    *inputs, method = bind()
    if args.action == "seal":
        need(not OUT.exists(),"fresh resistance electricity share study")
        claim(FREEZE,method)
        print(digest(FREEZE))
        return
    need(read(FREEZE) == method and digest(FREEZE) == args.freeze_sha256,"pinned auxiliary share method")
    marker = {"study":method["study"],"freeze_sha256":args.freeze_sha256}
    first,study = OUT/"first-attempt.json",OUT/"study.json"
    if args.action == "capture":
        OUT.mkdir()
        claim(first,marker)
        claim(study,build(*inputs,marker))
        print(digest(study))
        return
    need(read(first) == marker and digest(study) == args.study_sha256,"pinned auxiliary share result")
    if args.action == "replay":
        need(encode(build(*inputs,marker)) == study.read_bytes(),"byte-identical auxiliary electricity replay")
        print(args.study_sha256)
    else:
        from audit_energy_share import audit
        sys.stdout.buffer.write(encode(audit(*inputs,read(study),marker) | {"study_sha256":args.study_sha256}))


if __name__ == "__main__":
    main()
