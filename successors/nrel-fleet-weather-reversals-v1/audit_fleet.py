"""Check fleet rank certificates by direct primal/dual and search replay."""

from collections import Counter
from fractions import Fraction as Q
from itertools import accumulate,pairwise

from run_fleet import need


def build_program(centres,budget,mean,blocks,pairs,sites,pooled):
    """Reconstruct matrix columns from changes in bin mass and linear measurements."""
    bins = len(centres)
    prefixes = bins-1
    uniform = Q(1,bins)
    groups = len(blocks)
    limits = []
    for _ in blocks:
        limits.extend([uniform]*bins+[budget])
        if mean:
            limits.extend((0,0))
    if pooled:
        limits.extend([0]*(2*prefixes))
    base = [(sum(row[1] for row in sites[high])-sum(row[0] for row in sites[low]))*uniform
            for high,low in pairs]
    shift = max(base)+1 if pairs else 0
    limits.extend(shift-x for x in base)
    columns = []
    for block,(site,population) in enumerate(blocks):
        for sign in (1,-1):
            for index in range(prefixes):
                dm = [0]*bins
                dm[index],dm[index+1] = sign,-sign
                dc = sum(x*t for x,t in zip(dm,centres,strict=True))
                prefix = list(accumulate(dm))[:-1]
                local = [-x for x in dm]+[abs(dc)]
                if mean:
                    local.extend((-dc,dc))
                column = [0]*(block*len(local))+local+[0]*((groups-block-1)*len(local))
                if pooled:
                    for x in prefix:
                        column.extend((population*x,-population*x))
                for high,low in pairs:
                    if site == high:
                        column.append(sum(x*row[1] for x,row in zip(dm,sites[high],strict=True)))
                    elif site == low:
                        column.append(-sum(x*row[0] for x,row in zip(dm,sites[low],strict=True)))
                    else:
                        column.append(0)
                columns.append(column)
    if pooled:
        columns.append([0]*(len(limits)-len(pairs))+[1]*len(pairs))
    return columns,limits,shift


def check_lp(certificate,columns,limits,objective):
    p = tuple(map(Q,certificate["primal"]))
    d = tuple(map(Q,certificate["dual"]))
    value = Q(certificate["objective"])
    need(len(p) == len(columns) == len(objective) and len(d) == len(limits) and min(p) >= 0 and min(d) >= 0,
         "literal nonnegative primal and dual sizes")
    need(all(sum(x*t for x,t in zip(row,p,strict=True)) <= b
             for row,b in zip(zip(*columns,strict=True),limits,strict=True)), "literal primal feasibility")
    need(all(sum(x*y for x,y in zip(col,d,strict=True)) >= c for col,c in zip(columns,objective,strict=True)),
         "literal dual feasibility")
    need(sum(x*c for x,c in zip(p,objective,strict=True)) == value
         == sum(x*b for x,b in zip(d,limits,strict=True)), "zero primal-dual gap")
    return p,d,value


def check_weather(weather,active,p,sites,pairs,centres,gaps,budget,mean,expected):
    literal = {int(site):list(map(Q,values)) for site,values in weather.items()}
    need(literal.keys() == sites.keys(),"all sites represented in the witness")
    bins = len(centres)
    half = len(gaps)
    width = 2*half
    if p is not None:
        original = {}
        blocks = [p[i:i+width] for i in range(0,len(p)-1,width)]
        for i,col in enumerate(blocks):
            v = (0,*(a-b for a,b in zip(col[:half],col[half:],strict=True)),0)
            mix = [Q(1,bins)+b-a for a,b in pairwise(v)]
            for site in [active[i]] if i < len(active) else (sites.keys()-set(active)):
                original[site] = mix
        need(literal == original,"attaining weather read back from exact primal")
    need(all(sum(w) == 1 and len(w) == bins and min(w) >= 0 for w in literal.values()),"valid site distributions")
    need(all(sum(row) == Q(len(sites),bins) for row in zip(*literal.values(),strict=True)),"uniform pooled weather")
    for weights in literal.values():
        cumulative = list(accumulate(x-Q(1,bins) for x in weights))[:-1]
        need(sum(abs(u)*g for u,g in zip(cumulative,gaps,strict=True)) <= budget,"site transport budget")
        if mean:
            need(sum(t*w for t,w in zip(centres,weights,strict=True)) == sum(centres)/bins,"site mean temperature fixed")
    reversals = []
    for high,low in pairs:
        a = sum(w*u[1] for w,u in zip(literal[high],sites[high],strict=True))
        b = sum(w*u[0] for w,u in zip(literal[low],sites[low],strict=True))
        if a < b:
            reversals.append([high,low])
    need(reversals == expected,"direct strict reversal census on all 55 comparisons")


def check_case(case,sites,pairs,centres,gaps,budget,mean,counts):
    columns,limits,_ = build_program(centres,budget,mean,[(0,1)],[],sites,False)
    ext = {}
    need(set(map(int,case["extrema"])) == sites.keys(),"complete site-wise extrema")
    for site,curve in sites.items():
        values = []
        for name,index,sign in (("minimum_upper",1,-1),("maximum_lower",0,1)):
            data = [x[index] for x in curve]
            coefs = [sign*(a-b) for a,b in pairwise(data)]
            proof = case["extrema"][str(site)][name]
            _,_,optimum = check_lp(proof,columns,limits,coefs+[-c for c in coefs])
            value = sum(data)/len(data)+sign*optimum
            need(Q(proof["runtime_share"]) == value,"literal site-wise runtime extreme")
            values.append(value)
            counts["site_extremum_certificates"] += 1
        ext[site] = values
    candidates = [(high,low) for high,low in pairs if ext[high][0] < ext[low][1]]
    need(case["candidate_pairs"] == [list(pair) for pair in candidates],"exact candidate screen over all 55 pairs")
    archived = case["certificates"]
    proofs = {}
    for key,cert in archived.items():
        mask = int(key)
        edges = [pair for i,pair in enumerate(candidates) if mask & (1 << i)]
        need(0 < mask < 1 << len(candidates),"nonempty exact subset mask")
        active = sorted({site for pair in edges for site in pair})
        blocks = [(site,1) for site in active]
        if len(active) < len(sites):
            blocks.append((None,len(sites)-len(active)))
        c,b,shift = build_program(centres,budget,mean,blocks,edges,sites,True)
        p,d,value = check_lp(cert,c,b,[0]*(len(c)-1)+[1])
        margin = shift-value
        need(margin == Q(cert["minimum_maximum_adverse_contrast"]),"certified simultaneous adverse contrast")
        active_comparison = [1 << i for i in range(len(candidates)) if mask & (1 << i)]
        weights = d[-len(edges):]
        need(sum(weights) == 1,"verified convex comparison weights")
        conflict = sum(bit for bit,y in zip(active_comparison,weights,strict=True) if y > 0) if margin >= 0 else None
        proofs[mask] = margin,conflict,p,active
        counts["subset_certificates"] += 1

    start = (1 << len(candidates))-1
    waiting = {start} if start else set()
    processed = set()
    used = set()
    attained = None
    for mask,source in case["search_steps"]:
        need(waiting and mask == min(waiting,key=lambda x:(-x.bit_count(),x)) and source in proofs,
             "largest remaining candidate checked next")
        waiting.remove(mask)
        processed.add(mask)
        if source != mask:
            need(source in used,"borrowed conflict was already certified")
        used.add(source)
        margin,cut,_,_ = proofs[source]
        if margin < 0:
            need(source == mask and attained is None,"first attaining subset is the current certified case")
            attained = mask
            break
        need(cut and cut & mask == cut,"valid conflict contained in subset")
        waiting.update(mask ^ (1 << i) for i in range(len(candidates)) if cut & (1 << i)
                       and mask ^ (1 << i) not in processed)
        counts["failed_search_steps"] += 1
    if attained is None:
        need(not (waiting-{0}) and case["maximum"] == 0 and case["selected_pairs"] == [],"complete exclusion of every nonempty subset")
        check_weather(case["weather"],[],None,sites,pairs,centres,gaps,budget,mean,[])
    else:
        need(attained == case["selected_mask"] and case["maximum"] == attained.bit_count()
             and max((x.bit_count() for x in waiting),default=0) <= case["maximum"],
             "attaining subset matches the remaining cardinality upper bound")
        expected = [list(pair) for i,pair in enumerate(candidates) if attained & (1 << i)]
        need(case["selected_pairs"] == expected,"selected comparisons agree")
        _,_,p,active = proofs[attained]
        check_weather(case["weather"],active,p,sites,pairs,centres,gaps,budget,mean,expected)
    need(used == set(proofs) and len(processed) == len(case["search_steps"]),
         "all retained certificates and search steps used")
    counts["fleet_witnesses_checked"] += 1


def audit(plan,weather,base,radius,previous,result,marker):
    need(all(result[k] == v for k,v in marker.items()),"same sealed fleet result")
    centres = list(map(Q,result["centres_F"]))
    need(centres == [sum(map(Q,label.split("_")))/2 for label in weather["common_bins_F"]],
         "literal bin centres from published labels")
    gaps = [b-a for a,b in pairwise(centres)]
    source_bins = radius["matched_bins_F"]
    models = list(base["rounding_models"].values())
    need(len(models) == 2,"both display-rounding models retained")
    pairs = [tuple(card["sites"]) if card["equal_bin_sign"] > 0 else tuple(reversed(card["sites"])) for card in radius["pairs"]]
    participating = {str(site) for pair in pairs for site in pair}
    sites = {}
    for site in sorted(participating):
        data = models[0]["sites"][site]
        ends = [tuple(map(Q,data["numeric_bins"][label][2:])) for label in source_bins]
        other = models[1]["sites"][site]["numeric_bins"]
        need(ends == [tuple(map(Q,other[label][2:])) for label in source_bins],"same literal site intervals")
        sites[int(site)] = ends
    need(len(sites) == 11 and len(pairs) == 55 and set(result["arms"]) == set(plan["arms"]),"complete site and pair scope")
    need(result["common_mix_previous_maxima"] == {k:v["maximum_simultaneous_reversals"] for k,v in previous["cases"].items()},
         "unchanged common-mix reference")
    counts = Counter()
    for arm,records in result["arms"].items():
        need(records.keys() == set(plan["per_site_budgets_F"]),"complete registered transport budgets")
        for budget,case in records.items():
            check_case(case,sites,pairs,centres,gaps,Q(budget),arm.endswith("equal_mean"),counts)
    for budget in plan["per_site_budgets_F"]:
        need(result["arms"]["pooled_uniform_equal_mean"][budget]["maximum"] <= result["arms"]["pooled_uniform"][budget]["maximum"],
             "additional mean constraint cannot improve the maximum count")
    return {"status":"PASS","site_pairs":len(pairs),"counts":dict(counts)}
