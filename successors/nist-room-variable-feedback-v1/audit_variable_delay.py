"""Verify variable-feedback extrema from independent forward state reachability."""

from bisect import bisect_left
from collections import Counter, defaultdict
from fractions import Fraction as Q

from audit_dual_delay import archive
from run_dual_delay import require

EXTREMA = ("min_correct","max_correct","min_false","max_false")
START = (0,0,())


def delay_range(domains, bad):
    a,b = domains["breach" if bad else "confirmation"]
    return range(a,b+1)


def next_state(old,i,cap):
    if old is None:
        return None
    spent, dates, unresolved = old
    held = []
    for due,day,bad in unresolved:
        if due > i:
            held.append((due,day,bad))
        elif bad:
            dates |= 1 << day
            spent += 1
    return None if dates.bit_count()==cap else (spent,dates,tuple(held))


def permits(state, day, allocation, date_cap, slots):
    if state is None:
        return False
    spent, dates, unresolved = state
    occupied = dates | (1 << day)
    for _,other,_ in unresolved:
        occupied |= 1 << other
    require(len(unresolved)<=date_cap*slots and spent+len(unresolved)<=date_cap*slots,"full monthly reservations")
    if dates & (1 << day) or occupied.bit_count()>date_cap:
        return False
    if allocation==0:
        return spent+len(unresolved)<date_cap*slots
    return sum(other==day for _,other,_ in unresolved)<slots


def acceptance(rows,domains,cap,slots):
    issues = tuple(row[0] for row in rows)
    table = {(START,START):(0,0,0,0)}
    checked = 0
    for i,(issue,day,bad,base) in enumerate(rows):
        require(base>issue,"the current result cannot precede admission")
        # Map each clock band to the observation index, using the literal issue hours.
        due_indices = sorted({bisect_left(issues,base+delay) for delay in delay_range(domains,bad)})
        after = {}
        for pair,score in table.items():
            taken = [permits(state,day,j,cap,slots) for j,state in enumerate(pair)]
            change = int(taken[1])-int(taken[0])
            rewards = (0,0,change,change) if bad else (change,change,0,0)
            total = tuple(a+b for a,b in zip(score,rewards,strict=True))
            for due in due_indices if any(taken) else (None,):
                advanced = []
                for state,declared in zip(pair,taken,strict=True):
                    if declared:
                        spent,dates,pending = state
                        state = spent,dates,tuple(sorted((*pending,(due,day,bad))))
                    advanced.append(next_state(state,i+1,cap))
                key = tuple(advanced)
                old = after.setdefault(key,total)
                after[key] = (min(old[0],total[0]),max(old[1],total[1]),min(old[2],total[2]),max(old[3],total[3]))
        checked += len(table)
        table = after
    score = list(zip(*table.values(),strict=True))
    return dict(zip(EXTREMA,[min(score[0]),max(score[1]),min(score[2]),max(score[3])],strict=True)),checked


def witness(rows, domains, cap, slots, tape):
    require(type(tape) is int and 0<=tape<1 << (5*len(rows)),"literal monthly witness tape")
    history = [[],[]]
    for i,(issue,day,bad,base) in enumerate(rows):
        token = (tape >> (5*i)) & 31
        allowed = delay_range(domains,bad)
        delay = token-1 if token else allowed.start
        require(delay in allowed,"witness delivery band is allowed")
        issued = False
        for arm,ledger in enumerate(history):
            future = [date for receipt,date,_ in ledger if receipt>issue]
            false_dates = {date for receipt,date,false in ledger if false and receipt<=issue}
            used = sum(receipt>issue or false for receipt,_,false in ledger)
            if day in false_dates or len(false_dates.union(future,[day]))>cap:
                continue
            if (used>=cap*slots if arm==0 else future.count(day)>=slots):
                continue
            ledger.append((base+delay,day,bad))
            issued = True
        require(issued == bool(token),"all prescribed delays correspond to a declaration on the common tape")
    counts = []
    for arm,ledger in enumerate(history):
        false = Counter(day for _,day,bad in ledger if bad)
        total = sum(false.values())
        require(total<=cap*slots and len(false)<=cap and (arm==0 or all(v<=slots for v in false.values())),
                "eventual false calls meet the declared reservations")
        counts.extend((len(ledger)-total,total))
    return counts


def audit(plan,old_plan,hour_plan,context,prior,study,marker):
    _,_,_,_,separate = context
    literal = archive(context,hour_plan)
    cohorts = defaultdict(list)
    for end,room,hour,first,_,_,scores in literal:
        month = end.strftime("%m")
        cut = separate["scores"][plan["score"]]["by_month"][month]["year1_cutoffs_K"][f"{month}:{room}"]
        if cut is not None and scores[plan["score"]] <= Q(cut):
            issue = hour-hour_plan["horizon_h"]
            cohorts[end.strftime("%Y-%m")].append((issue,end.day,first is not None,hour if first is None else issue+first))
    require(all(study[k]==v for k,v in marker.items())
            and study["eligible_by_month"]=={m:len(rows) for m,rows in cohorts.items()}
            and set(study["cards"])==set(plan["delay_classes_h"]),"all independently reconstructed eligible rows and modes")
    previous = prior["cards"][f"{plan['score']}:{plan['cutoffs']}"][plan["feedback"]]
    require(previous["eligible"]==sum(map(len,cohorts.values())),"same constant-delay eligible cohort")
    cap,slots = old_plan["date_cap"],old_plan["per_day_slots"]
    counters = Counter()
    attained = {}
    for arm,domains in plan["delay_classes_h"].items():
        card = study["cards"][arm]
        require(card["months"].keys()==cohorts.keys(),"every target-month subproblem proven")
        total = {k:0 for k in EXTREMA}
        witness_totals = {k:[0,0,0,0] for k in EXTREMA}
        for month,rows in cohorts.items():
            info = card["months"][month]
            expected,states = acceptance(rows,domains,cap,slots)
            require(set(info["extrema"])==set(expected) and 1<=info["states"]<=plan["maximum_states_per_month"],
                    "complete reported extrema and registered search size")
            counters["forward_states_checked"] += states
            counters["monthly_domains_verified"] += 1
            for key,extreme in expected.items():
                item = info["extrema"][key]
                outcome = witness(rows,domains,cap,slots,item["tape"])
                j = int(key.endswith("false"))
                require(outcome[2+j]-outcome[j]==extreme==item["delta"],"independent exact extremum and attaining tape")
                total[key] += extreme
                witness_totals[key] = [a+b for a,b in zip(witness_totals[key],outcome,strict=True)]
                counters["paired_witnesses_verified"] += 1
        require(card["extrema_daily_minus_shared"]==total,"monthly extrema combine on a single full-year tape")
        for a,b,shared,daily in previous["grid"]:
            if a in range(domains["breach"][0],domains["breach"][1]+1) and b in range(
                    domains["confirmation"][0],domains["confirmation"][1]+1):
                require(total["min_correct"]<=daily[0]-shared[0]<=total["max_correct"]
                        and total["min_false"]<=daily[1]-shared[1]<=total["max_false"],
                        "every inherited constant-delay row is included")
                counters["constant_delay_controls_verified"] += 1
        if arm=="immediate_control":
            _,_,shared,daily = previous["grid"][0]
            require(all(x==shared[:2]+daily[:2] for x in witness_totals.values()),"immediate control retains exact counts")
        attained[arm] = witness_totals
    return {"status":"PASS","literal_issue_roles":len(literal),"eligible_forecasts":previous["eligible"],**counters,
            "witness_counts_shared_correct_false_daily_correct_false":attained}
