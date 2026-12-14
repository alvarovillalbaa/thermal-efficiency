"""Reconstruct conditional count bounds with forward release-band reachability."""

from bisect import bisect_left
from collections import Counter, defaultdict
from fractions import Fraction as Q
from itertools import groupby, product

from audit_variable_delay import archive, delay_range, witness
from run_tradeoff import require


def forward(rows,domains,cap,slots,limit):
    hourly = [(hour,list(cases)) for hour,cases in groupby(rows,key=lambda row:row[0])]
    issues = [hour for hour,_ in hourly]
    start = (0,0,0)
    states = {(start,start,()):{0:(0,0)}}
    visited = 0
    for now,(_,group) in enumerate(hourly):
        merged = {}
        target_day = group[0][1]
        for (shared,daily,pending),scores in states.items():
            groups = Counter(pending)
            choices = []
            for entry,n in sorted(groups.items()):
                earliest,latest,_,_,_ = entry
                require(now<=latest,"no report passes its latest observable issue")
                options = (0,) if now<earliest else (n,) if now==latest else range(n+1)
                choices.append((entry,n,options))
            for releases in product(*(allowed for _,_,allowed in choices)):
                ledgers = [None if state is None else list(state) for state in (shared,daily)]
                outstanding = []
                for ((first,last,day,bad,mask),n,_),released in zip(choices,releases,strict=True):
                    if released and bad:
                        for k,ledger in enumerate(ledgers):
                            if ledger is not None and mask & (1 << k):
                                ledger[1] |= 1 << day
                                ledger[2] += released
                    outstanding.extend([(max(now+1,first),last,day,bad,mask)]*(n-released))
                for k,ledger in enumerate(ledgers):
                    if ledger is not None and ledger[0]+ledger[1].bit_count()==cap:
                        ledgers[k] = None
                keep = []
                for first,last,day,bad,mask in outstanding:
                    for k,ledger in enumerate(ledgers):
                        if not mask & (1 << k):
                            continue
                        if ledger is None:
                            mask &= ~(1 << k)
                        elif ledger[1] & (1 << day) and (k==1 or bad):
                            mask &= ~(1 << k)
                            if k==0:
                                ledger[2] += 1
                    if mask:
                        keep.append((first,last,day,bad,mask))
                for k,ledger in enumerate(ledgers):
                    if ledger is not None:
                        live = 1 << target_day
                        for _,_,day,_,mask in keep:
                            if mask & (1 << k):
                                live |= 1 << day
                        ledger[0] += (ledger[1] & ~live).bit_count()
                        ledger[1] &= live
                correct = false = 0
                for issue,day,bad,base in group:
                    ask = 0
                    for k,ledger in enumerate(ledgers):
                        if ledger is None:
                            continue
                        past,confirmed,spent = ledger
                        pending_days = [d for _,_,d,_,mask in keep if mask & (1 << k)]
                        reserved = confirmed
                        for d in pending_days:
                            reserved |= 1 << d
                        require(spent+len(pending_days)<=cap*slots and past+reserved.bit_count()<=cap,
                                "state reservations cover all unresolved reports")
                        reserved |= 1 << day
                        held = pending_days.count(day) if k else spent+len(pending_days)
                        if not confirmed & (1 << day) and past+reserved.bit_count()<=cap and held<(slots if k else cap*slots):
                            ask |= 1 << k
                    if ask:
                        band = delay_range(domains,bad)
                        first = bisect_left(issues,base+band.start)
                        last = bisect_left(issues,base+band.stop-1)
                        require(issue<base and first>now,"no feedback at its own issue")
                        keep.append((first,last,day,bad,ask))
                    change = int(bool(ask & 2))-int(bool(ask & 1))
                    correct += change*(not bad)
                    false += change*bad
                key = (*(None if x is None else tuple(x) for x in ledgers),tuple(sorted(keep)))
                target = merged.setdefault(key,{})
                for f,(lo,hi) in scores.items():
                    f += false
                    a,b = target.get(f,(lo+correct,hi+correct))
                    target[f] = min(a,lo+correct),max(b,hi+correct)
        visited += len(states)
        require(visited<=limit,"registered independent forward state budget")
        states = merged
    expected = {}
    for scores in states.values():
        for f,(lo,hi) in scores.items():
            a,b = expected.get(f,(lo,hi))
            expected[f] = min(a,lo),max(b,hi)
    return expected,visited


def monthly_bounds(record):
    return {int(f):(row["minimum"]["correct_delta"],row["maximum"]["correct_delta"])
            for f,row in record.items()}


def exhaustive_month_join(months):
    result = {}
    for combo in product(*(x.items() for x in months)):
        f = sum(key for key,_ in combo)
        low = sum(b[0] for _,b in combo)
        high = sum(b[1] for _,b in combo)
        a,b = result.get(f,(low,high))
        result[f] = min(a,low),max(b,high)
    return result


def audit(plan,caps,hour,context,constant,previous,marker,saved):
    _,_,_,_,separate = context
    source = archive(context,hour)
    cohorts = defaultdict(list)
    for end,room,clock,first,_,_,scores in source:
        month = end.strftime("%m")
        cut = separate["scores"][plan["score"]]["by_month"][month]["year1_cutoffs_K"][f"{month}:{room}"]
        if cut is not None and scores[plan["score"]]<=Q(cut):
            issue = clock-hour["horizon_h"]
            cohorts[end.strftime("%Y-%m")].append((issue,end.day,first is not None,clock if first is None else issue+first))
    require(all(saved[k]==v for k,v in marker.items())
            and saved["eligible_by_month"]==previous["eligible_by_month"]=={k:len(v) for k,v in cohorts.items()}
            and set(saved["cards"])==set(plan["delay_classes_h"]), "complete literal cohort and delay domains")
    cap,slots = caps["date_cap"],caps["per_day_slots"]
    coins = constant["cards"][f"{plan['score']}:{plan['cutoffs']}"][plan["feedback"]]
    counters = Counter()
    for arm,domains in plan["delay_classes_h"].items():
        record = saved["cards"][arm]
        require(set(record["months"])==set(cohorts),"complete target-month domain")
        month_bounds = []
        for month,rows in cohorts.items():
            bounds,visited = forward(rows,domains,cap,slots,plan["maximum_states_per_month"])
            actual = record["months"][month]
            require(bounds==monthly_bounds(actual["by_false_delta"])
                    and 1<=actual["states"]<=plan["maximum_states_per_month"],"same exact monthly conditional bounds")
            counters["forward_states_checked"] += visited
            counters["monthly_domains_verified"] += 1
            month_bounds.append(bounds)
            for f,extrema in actual["by_false_delta"].items():
                for endpoint in extrema.values():
                    outcome = witness(rows,domains,cap,slots,endpoint["tape"])
                    require(outcome==endpoint["counts"] and outcome[3]-outcome[1]==int(f)
                            and outcome[2]-outcome[0]==endpoint["correct_delta"],"literal shared tape reproduces both endpoints")
                    counters["monthly_tapes_verified"] += 1
        campaign = exhaustive_month_join(month_bounds)
        table = record["by_false_delta"]
        require(campaign==monthly_bounds(table),"exact three-month conditional bounds")
        marginal = previous["cards"][arm]["extrema_daily_minus_shared"]
        require((min(campaign),max(campaign),min(v[0] for v in campaign.values()),max(v[1] for v in campaign.values()))
                ==tuple(marginal[k] for k in ("min_false","max_false","min_correct","max_correct")), "same prior marginal bounds")
        for f,extrema in table.items():
            for label,endpoint in extrema.items():
                parts = endpoint["monthly_false_deltas"]
                require(set(parts)==set(cohorts) and sum(map(int,parts.values()))==int(f),"complete compatible monthly false differences")
                counts = [record["months"][name]["by_false_delta"][key][label]["counts"] for name,key in parts.items()]
                total = [sum(v) for v in zip(*counts,strict=True)]
                require(total==endpoint["counts"] and total[3]-total[1]==int(f)
                        and total[2]-total[0]==endpoint["correct_delta"],"campaign endpoint uses one tape per month")
                counters["campaign_endpoints_verified"] += 1
        gains = record["best_correct_gain_with_no_extra_false"]
        require(gains=={"daily":max((b for f,(_,b) in campaign.items() if f<=0),default=None),
                        "shared":max((-a for f,(a,_) in campaign.items() if f>=0),default=None)},
                "verified maxima conditional on no additional false calls")
        for a,b,shared,daily in coins["grid"]:
            if a in delay_range(domains,True) and b in delay_range(domains,False):
                f,c = daily[1]-shared[1],daily[0]-shared[0]
                require(f in campaign and campaign[f][0]<=c<=campaign[f][1],"each constant delay remains in its joint slice")
                counters["constant_delay_controls_verified"] += 1
    return {"status":"PASS","literal_issue_roles":len(source),"eligible_forecasts":sum(map(len,cohorts.values())),**counters}
