"""Certify rank reversals under simultaneous site-specific weather mixtures."""

import argparse
from fractions import Fraction as Q
from heapq import heappop, heappush
from itertools import pairwise
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
PARENT = HERE.with_name("nrel-joint-weather-reversals-v1.0.1")
RECEIPT = OWNER / "docs/results/2026/12-03/nrel-joint-weather-reversals-verification.json"
FREEZE = HERE / "freeze.json"
OUT = HERE / "results"

sys.path.insert(0,str(PARENT))
import run_encoded as parent
from run_encoded import digest, encode, need, read


def claim(path, value):
    data = encode(value)
    with path.open("xb") as file:
        file.write(data)


def bind():
    plan = read(HERE/"protocol.json")
    receipt = read(RECEIPT)
    pin = plan["joint_verification_sha256"]
    need(pin == digest(RECEIPT) and receipt["exact_replay"] and
         receipt["status"] == receipt["independent_audit"]["status"] == "PASS", "verified joint weather parent")
    sources = receipt["files_sha256"] | {str(RECEIPT.relative_to(OWNER)):pin}
    for path, expected in sources.items():
        src = OWNER/path
        need(src.resolve() == src and src.is_relative_to(OWNER) and digest(src) == expected, "confined verified input")
    _,weather,_,base,radius,method = parent.bind()
    before = PARENT/"results/study.json"
    need(read(parent.FREEZE) == method and digest(parent.FREEZE) == receipt["freeze_sha256"]
         and digest(before) == receipt["study_sha256"], "same audited weather comparisons")
    names = ("README.md","protocol.json","run_fleet.py","audit_fleet.py")
    freeze = {"study":plan["study"],"source_sha256":sources,"files_sha256":{n:digest(HERE/n) for n in names}}
    return plan,weather,base,radius,read(before),freeze


def sparse_subtract(target, pivot, factor):
    for key,value in pivot.items():
        difference = target.get(key,0) - factor*value
        if difference:
            target[key] = difference
        else:
            target.pop(key,None)


def solve_lp(rows, limits, objective, max_steps):
    # Exact simplex with a feasible slack basis. Bland pivots keep ties reproducible.
    n,m = len(objective),len(rows)
    rhs = n+m
    table = []
    for i,(row,limit) in enumerate(zip(rows,limits,strict=True)):
        need(limit >= 0,"feasible uniform weather basis")
        entry = {j:Q(x) for j,x in enumerate(row) if x}
        entry[n+i] = Q(1)
        if limit:
            entry[rhs] = Q(limit)
        table.append(entry)
    basis = list(range(n,n+m))
    cost = {i:-Q(x) for i,x in enumerate(objective) if x}
    for _ in range(max_steps):
        enter = min((i for i,x in cost.items() if i != rhs and x < 0),default=None)
        if enter is None:
            primal = [Q(0)]*n
            for idx,row in zip(basis,table,strict=True):
                if idx < n:
                    primal[idx] = row.get(rhs,Q(0))
            return primal,[cost.get(i,Q(0)) for i in range(n,rhs)]
        choices = [(row.get(rhs,0)/row[enter],basis[i],i)
                   for i,row in enumerate(table) if row.get(enter,0) > 0]
        need(bool(choices),"bounded objective in weather polytope")
        _,_,leave = min(choices)
        normalizer = table[leave][enter]
        pivot = {i:v/normalizer for i,v in table[leave].items()}
        table[leave] = pivot
        for i,row in enumerate(table):
            if i != leave and enter in row:
                sparse_subtract(row,pivot,row[enter])
        sparse_subtract(cost,pivot,cost[enter])
        basis[leave] = enter
    raise ValueError("fleet exact simplex exceeded registered pivot budget")


def dot(left,right):
    return sum(a*b for a,b in zip(left,right,strict=True))


def slopes(curve):
    return [a-b for a,b in pairwise(curve)]


def split(prefix):
    return prefix + [-x for x in prefix]


def geometry(gaps,budget,mean,populations,pooled,comparison_column):
    n = len(gaps)
    width = 2*n
    rows,limits = [],[]
    for block in range(len(populations)):
        start = block*width

        def append(values,limit):
            rows.append([0]*start+values+[0]*(width*(len(populations)-block-1)+comparison_column))
            limits.append(limit)

        for i in range(n+1):
            append(split([int(j == i-1)-int(j == i) for j in range(n)]),Q(1,n+1))
        append(gaps+gaps,budget)
        if mean:
            append(split(gaps),0)
            append(split([-g for g in gaps]),0)
    if pooled:
        for i in range(n):
            weights = [x for count in populations
                       for x in split([count if j == i else 0 for j in range(n)])]
            rows.extend([weights+[0],[-x for x in weights]+[0]])
            limits.extend([0,0])
    return rows,limits


def value_certificate(rows,limits,objective,max_steps):
    primal,dual = solve_lp(rows,limits,objective,max_steps)
    maximum = dot(primal,objective)
    need(min(primal) >= 0 and min(dual) >= 0 and maximum == dot(limits,dual)
         and all(dot(row,primal) <= b for row,b in zip(rows,limits,strict=True)), "matching primal and dual objective")
    return {"primal":primal,"dual":dual,"objective":maximum}


def extract_curves(base,radius):
    bins = radius["matched_bins_F"]
    groups = []
    for model in base["rounding_models"].values():
        groups.append({int(i):tuple(tuple(map(Q,row["numeric_bins"][b][2:])) for b in bins)
                       for i,row in model["sites"].items()})
    need(all(g == groups[0] for g in groups),"identical rounding endpoints in both models")
    pair_order = []
    for card in radius["pairs"]:
        a,b = card["sites"]
        pair_order.append((a,b) if card["equal_bin_sign"] > 0 else (b,a))
    participants = {site for pair in pair_order for site in pair}
    return {site: groups[0][site] for site in participants},pair_order


def site_extrema(sites,gaps,budget,mean,max_steps):
    rows,limits = geometry(gaps,budget,mean,[1],False,0)
    results = {}
    for site,values in sorted(sites.items()):
        row = {}
        for name,i,direction in (("minimum_upper",1,-1),("maximum_lower",0,1)):
            curve = [p[i] for p in values]
            obj = split([direction*x for x in slopes(curve)])
            proof = value_certificate(rows,limits,obj,max_steps)
            row[name] = proof | {"runtime_share":sum(curve)/len(curve)+direction*proof["objective"]}
        results[site] = row
    return results


def subset_lp(sites,pairs,gaps,budget,mean):
    active = sorted({site for pair in pairs for site in pair})
    inactive = len(sites)-len(active)
    populations = [1]*len(active)+([inactive] if inactive else [])
    rows,limits = geometry(gaps,budget,mean,populations,True,1)
    split_columns = len(gaps)*2
    step_count = split_columns*len(populations)
    contrasts = []
    for high,low in pairs:
        a,b = ([endpoint[k] for endpoint in sites[site]] for site,k in ((high,1),(low,0)))
        block_values = {high:slopes(a),low:[-x for x in slopes(b)]}
        line = [x for site in active for x in split(block_values.get(site,[0]*len(gaps)))]
        if inactive:
            line.extend([0]*split_columns)
        d0 = (sum(a)-sum(b))/len(a)
        contrasts.append((line+[1],d0))
    shift = max(b for _,b in contrasts)+1
    need(shift > 0 and all(d > 0 for _,d in contrasts),"strict adverse baseline order")
    rows.extend(row for row,_ in contrasts)
    limits.extend(shift-d for _,d in contrasts)
    return rows,limits,[0]*step_count+[1],shift,active,inactive


def weather_weights(primal,active,sites,gaps):
    n = len(gaps)
    by_site = {}
    blocks = [primal[i:i+2*n] for i in range(0,len(primal)-1,2*n)]
    for i,block in enumerate(blocks):
        prefix = [0,*(a-b for a,b in zip(block[:n],block[n:],strict=True)),0]
        weights = [Q(1,n+1)+b-a for a,b in pairwise(prefix)]
        if i < len(active):
            by_site[active[i]] = weights
        else:
            need(i == len(active),"single pooled reservoir")
            for site in set(sites)-set(active):
                by_site[site] = weights
    return by_site


def members(mask,candidates):
    return [value for i,value in enumerate(candidates) if mask & (1 << i)]


def search(sites,candidates,gaps,budget,mean,max_steps):
    if not candidates:
        return {"certificates":{},"search_steps":[],"maximum":0,"selected_pairs":[],
                "weather":{site:[Q(1,len(gaps)+1)]*(len(gaps)+1) for site in sites}}
    start = (1 << len(candidates))-1
    queue = [(-start.bit_count(),start)]
    enqueued = {start}
    certificates,conflicts,steps = {},{},[]
    while queue:
        _,mask = heappop(queue)
        if mask == 0:
            break
        source = next((p for p,cut in conflicts.items() if mask & cut == cut),None)
        if source is None:
            pairs = members(mask,candidates)
            rows,limits,obj,shift,active,_ = subset_lp(sites,pairs,gaps,budget,mean)
            proof = value_certificate(rows,limits,obj,max_steps)
            margin = shift-proof["objective"]
            certificates[mask] = proof | {"minimum_maximum_adverse_contrast":margin}
            steps.append([mask,mask])
            if margin < 0:
                return {"certificates":certificates,"search_steps":steps,"maximum":len(pairs),
                        "selected_pairs":pairs,"selected_mask":mask,
                        "weather":weather_weights(proof["primal"],active,sites,gaps)}
            indices = [i for i in range(len(candidates)) if mask & (1 << i)]
            contrasts = proof["dual"][-len(indices):]
            need(sum(contrasts) == 1,"infeasible reversal support has unit weight")
            cut = sum(1 << i for i,d in zip(indices,contrasts,strict=True) if d > 0)
            need(cut != 0,"nonempty conflict support")
            conflicts[mask] = cut
            source = mask
        else:
            steps.append([mask,source])
        cut = conflicts[source]
        for i in range(len(candidates)):
            bit = 1 << i
            if cut & bit and (child := mask ^ bit) not in enqueued:
                enqueued.add(child)
                heappush(queue,(-child.bit_count(),child))
    return {"certificates":certificates,"search_steps":steps,"maximum":0,"selected_pairs":[],
            "weather":{site:[Q(1,len(gaps)+1)]*(len(gaps)+1) for site in sites}}


def build(plan,weather,base,radius,previous,marker):
    centres = list(map(Q,radius["centres_F"]))
    gaps = [b-a for a,b in pairwise(centres)]
    sites,pairs = extract_curves(base,radius)
    need(len(sites) == plan["expected_sites"] and len(pairs) == 55 and weather["common_bins_F"] == radius["matched_bins_F"],
         "all eleven sites, six bins and pair identities retained")
    arms = {}
    for arm in plan["arms"]:
        mean = arm == "pooled_uniform_equal_mean"
        arms[arm] = cases = {}
        for label in plan["per_site_budgets_F"]:
            budget = Q(label)
            ext = site_extrema(sites,gaps,budget,mean,plan["maximum_pivots_per_lp"])
            candidates = [(high,low) for high,low in pairs
                          if ext[high]["minimum_upper"]["runtime_share"] < ext[low]["maximum_lower"]["runtime_share"]]
            cert = search(sites,candidates,gaps,budget,mean,plan["maximum_pivots_per_lp"])
            cases[label] = {"extrema":ext,"candidate_pairs":candidates,**cert}
            print(f"{arm} at {label} F: {cert['maximum']} reversals, {len(cert['certificates'])} exact subset LPs",
                  file=sys.stderr,flush=True)
    return marker | {"centres_F":centres,"arms":arms,"common_mix_previous_maxima":{
        k:r["maximum_simultaneous_reversals"] for k,r in previous["cases"].items()}}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action",choices=("seal","capture","replay","audit"))
    cli.add_argument("--freeze-sha256")
    cli.add_argument("--study-sha256")
    args = cli.parse_args()
    *inputs,method = bind()
    if args.action == "seal":
        need(not OUT.exists(),"fresh fleet weather study")
        claim(FREEZE,method)
        print(digest(FREEZE))
        return
    need(read(FREEZE) == method and digest(FREEZE) == args.freeze_sha256,"pinned fleet weather method")
    marker = {"study":method["study"],"freeze_sha256":args.freeze_sha256}
    first,study = OUT/"first-attempt.json",OUT/"study.json"
    if args.action == "capture":
        OUT.mkdir()
        claim(first,marker)
        claim(study,build(*inputs,marker))
        print(digest(study))
        return
    need(read(first) == marker and digest(study) == args.study_sha256,"pinned fleet weather outcome")
    if args.action == "replay":
        need(encode(build(*inputs,marker)) == study.read_bytes(),"byte-identical fleet weather replay")
        print(args.study_sha256)
    else:
        from audit_fleet import audit
        proof = audit(*inputs,read(study),marker)
        sys.stdout.buffer.write(encode(proof | {"study_sha256":args.study_sha256}))


if __name__ == "__main__":
    main()
