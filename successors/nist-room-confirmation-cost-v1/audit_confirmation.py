"""Verify minimum confirmation costs with independent forward delivery reachability."""

from bisect import bisect_left
from collections import Counter, defaultdict
from fractions import Fraction as Q
from itertools import groupby, product

from audit_variable_delay import archive, delay_range, witness
from run_tradeoff import require


def forward(rows,domains,cap,slots,limit):
    hourly = [(hour,list(cases)) for hour,cases in groupby(rows,key=lambda r:r[0])]
    issues = [hour for hour,_ in hourly]
    start = (0,0,0)
    states = {(start,start,()):{(0,0):(0,0)}}
    visited = 0

    def added_cost(bad,base,index):
        delay = 0 if bad else max(0,issues[index-1]+1-base)
        require(0<=delay<=24,"least confirmation delay in visible class")
        return int(delay>0),delay

    for now,(_,group) in enumerate(hourly):
        merged = {}
        target_day = group[0][1]
        for (shared,daily,pending),scores in states.items():
            groups = Counter(pending)
            choices = []
            for entry,n in sorted(groups.items()):
                earliest,latest,*_ = entry
                require(now<=latest,"no report passes its latest observable issue")
                options = (0,) if now<earliest else (n,) if now==latest else range(n+1)
                choices.append((entry,n,options))
            for releases in product(*(allowed for _,_,allowed in choices)):
                ledgers = [None if state is None else list(state) for state in (shared,daily)]
                outstanding = []
                added_n = added_h = 0
                for ((first,last,day,bad,mask,base),n,_),released in zip(choices,releases,strict=True):
                    if released:
                        if bad:
                            for k,ledger in enumerate(ledgers):
                                if ledger is not None and mask & (1 << k):
                                    ledger[1] |= 1 << day
                                    ledger[2] += released
                        else:
                            a,b = added_cost(bad,base,now)
                            added_n += a*released
                            added_h += b*released
                    outstanding.extend([(max(now+1,first),last,day,bad,mask,base)]*(n-released))
                for k,ledger in enumerate(ledgers):
                    if ledger is not None and ledger[0]+ledger[1].bit_count()==cap:
                        ledgers[k] = None
                keep = []
                for first,last,day,bad,mask,base in outstanding:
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
                        keep.append((first,last,day,bad,mask,base))
                    else:
                        a,b = added_cost(bad,base,first)
                        added_n += a
                        added_h += b
                for k,ledger in enumerate(ledgers):
                    if ledger is not None:
                        live = 1 << target_day
                        for _,_,day,_,mask,_ in keep:
                            if mask & (1 << k):
                                live |= 1 << day
                        ledger[0] += (ledger[1] & ~live).bit_count()
                        ledger[1] &= live
                correct = false = 0
                for issue,day,bad,base in group:
                    code = 0
                    for k,ledger in enumerate(ledgers):
                        if ledger is None:
                            continue
                        past,confirmed,spent = ledger
                        days = [d for _,_,d,_,mask,_ in keep if mask & (1 << k)]
                        reserved = confirmed
                        for d in days:
                            reserved |= 1 << d
                        require(spent+len(days)<=cap*slots and past+reserved.bit_count()<=cap,
                                "state reservations cover all unresolved reports")
                        reserved |= 1 << day
                        used = days.count(day) if k else spent+len(days)
                        if not confirmed & (1 << day) and past+reserved.bit_count()<=cap and used<(slots if k else cap*slots):
                            code |= 1 << k
                    if code:
                        allowed = delay_range(domains,bad)
                        first = bisect_left(issues,base+allowed.start)
                        last = bisect_left(issues,base+allowed.stop-1)
                        require(issue<base and first>now,"no feedback at its own issue")
                        keep.append((first,last,day,bad,code,0 if bad else base))
                    change = int(bool(code & 2))-int(bool(code & 1))
                    correct += change*(not bad)
                    false += change*bad
                key = (*(None if x is None else tuple(x) for x in ledgers),tuple(sorted(keep)))
                target = merged.setdefault(key,{})
                for (f,c),(n,h) in scores.items():
                    score = f+false,c+correct
                    cost = n+added_n,h+added_h
                    target[score] = min(cost,target.get(score,cost))
        visited += len(states)
        require(visited<=limit,"registered independent forward state budget")
        states = merged
    expected = {}
    for (_,_,pending),scores in states.items():
        extra = [added_cost(bad,base,first) for first,_,_,bad,_,base in pending]
        extra_n,extra_h = (sum(x[i] for x in extra) for i in range(2))
        for key,(n,h) in scores.items():
            cost = n+extra_n,h+extra_h
            expected[key] = min(cost,expected.get(key,cost))
    return expected,visited


def check_table(table,rows,domains,cap,slots,counts):
    for (f,c),row in table.items():
        flags = witness(rows,domains,cap,slots,row["tape"])
        delayed = [((row["tape"]//32**i) % 32)-1 for i,(_,_,is_false,_) in enumerate(rows)
                   if not is_false and ((row["tape"]//32**i) % 32)>1]
        require(flags==row["counts"] and (flags[3]-flags[1],flags[2]-flags[0])==(f,c)
                and row["cost"]==[len(delayed),sum(delayed)],"literal timestamped tape and distinct confirmation charges")
        counts["monthly_tapes_checked"] += 1


def decode(records):
    return {tuple(map(int,key.split("/"))):v for key,v in records.items()}


def audit(plan,source,caps,hour,context,previous,result,marker):
    _,_,_,_,separate = context
    literal = archive(context,hour)
    cohorts = defaultdict(list)
    for end,room,clock,first,_,_,scores in literal:
        month = end.strftime("%m")
        key = source["score"]
        cut = separate["scores"][key]["by_month"][month]["year1_cutoffs_K"][f"{month}:{room}"]
        if cut is not None and scores[key]<=Q(cut):
            issue = clock-hour["horizon_h"]
            cohorts[end.strftime("%Y-%m")].append((issue,end.day,first is not None,clock if first is None else issue+first))
    require(all(result[k]==v for k,v in marker.items())
            and result["eligible_by_month"]==previous["eligible_by_month"]=={k:len(v) for k,v in cohorts.items()}
            and set(result["months"])==set(cohorts),"same complete eligible issue roster")
    domains = source["delay_classes_h"][plan["domain"]]
    cap,slots = caps["date_cap"],caps["per_day_slots"]
    counts = Counter()
    month_costs = []
    for m,rows in cohorts.items():
        data = result["months"][m]
        table = decode(data["minimum_by_exact_deltas"])
        expected,states = forward(rows,domains,cap,slots,plan["maximum_states_per_month"])
        require({k:tuple(v["cost"]) for k,v in table.items()}==expected
                and 0<data["states"]<=plan["maximum_states_per_month"],"same exact monthly minimum costs")
        check_table(table,rows,domains,cap,slots,counts)
        counts["forward_states_checked"] += states
        month_costs.append(expected)
    expected = {}
    for part in product(*(m.items() for m in month_costs)):
        key = tuple(sum(p[0][i] for p in part) for i in range(2))
        cost = tuple(sum(p[1][i] for p in part) for i in range(2))
        expected[key] = min(cost,expected.get(key,cost))
        counts["monthly_combinations_checked"] += 1
    entries = decode(result["minimum_by_exact_deltas"])
    require({k:tuple(v["cost"]) for k,v in entries.items()}==expected,"same exact campaign minimum costs")
    for (f,c),row in entries.items():
        require(set(row["monthly_keys"])==set(cohorts),"one witness per month")
        parts = [result["months"][m]["minimum_by_exact_deltas"][k] for m,k in row["monthly_keys"].items()]
        total = [sum(x) for x in zip(*(p["counts"] for p in parts),strict=True)]
        require(row["counts"]==total and row["cost"]==[sum(p["cost"][i] for p in parts) for i in range(2)]
                and (total[3]-total[1],total[2]-total[0])==(f,c),"same attained multi-month counts and costs")
        counts["campaign_costs_checked"] += 1

    def check_target(key,satisfies):
        ordered = sorted((cost,f,c) for (f,c),cost in expected.items() if satisfies(f,c))
        need_key = None if not ordered else f"{ordered[0][1]}/{ordered[0][2]}"
        require(key==need_key,"same exact least-cost counterexample")

    names = list(map(str,plan["shared_gain_targets_at_equal_false"]))
    require(set(result["targets"]["equal_false"])==set(names),"complete target gain roster")
    for k in names:
        check_target(result["targets"]["equal_false"][k],lambda f,c:f==0 and -c>=int(k))
    check_target(result["targets"]["shared_gain_no_extra_false"],lambda f,c:f>=0 and c<0)
    return {"status":"PASS","eligible_forecasts":sum(map(len,cohorts.values())),**counts}
