"""Audit chronological scores, false-day unions and all frontier budgets."""

from bisect import bisect_left,bisect_right
from collections import Counter,defaultdict
from fractions import Fraction as Q
from functools import cache
from itertools import product
import sys

from run_frontier import ARMS,admission,bind,cli,encode,parent,recorded,require
from audit_peak import canonical_scores,literal_table


def independent_options(rows):
    good=sorted(score for _,_,score,bad in rows if not bad)
    bad=sorted(score for _,_,score,is_bad in rows if is_bad)
    first={}
    for d,_,score,wrong in rows:
        if wrong:
            first[d]=min(first.get(d,score),score)
    events=sorted(set(first.values()))
    options=[]
    for idx,begin in enumerate([None,*events]):
        end=events[idx] if idx<len(events) else None
        count=len(good) if end is None else bisect_left(good,end)
        level=max(begin,good[count-1]) if count and begin is not None else good[count-1] if count else begin
        false=0 if level is None else bisect_right(bad,level)
        days=frozenset(d for d,first_bad in first.items() if level is not None and first_bad<=level)
        options.append((level,count,false,days))
    return options


def preference(state):
    good,wrong,used,params=state
    return good,-wrong,-used,tuple(1 if p is None else -p for p in params)


def independent_family(rows,family,n,k):
    days=defaultdict(list)
    for date,room,value,right in rows:
        days["*" if family=="global" else date[5:7]].append((date,room,value,right))
    choices=[]
    columns=[]
    for part,series in sorted(days.items()):
        if family=="month_room":
            by_room=defaultdict(list)
            for row in series:
                by_room[row[1]].append(row)
            keys=sorted(by_room)
            groups=[independent_options(by_room[room]) for room in keys]
            columns.extend(f"{part}:{room}" for room in keys)
        else:
            groups=[independent_options(series)]
            columns.append(part)
        best={}
        for proposal in product(*groups):
            used=len(frozenset().union(*(item[3] for item in proposal)))
            state=(sum(item[1] for item in proposal),sum(item[2] for item in proposal),used,
                   tuple(item[0] for item in proposal))
            if used not in best or preference(state)>preference(best[used]):
                best[used]=state
        choices.append(best)

    @cache
    def fit(part,budget):
        if part==len(choices):
            return 0,0,0,()
        possible=[]
        for used,(a,b,c,q) in choices[part].items():
            if used<=budget:
                x,y,z,p=fit(part+1,budget-used)
                possible.append((a+x,b+y,c+z,q+p))
        return max(possible,key=preference)

    selection=fit(0,k)
    return {"thresholds_K":dict(zip(columns,selection[3],strict=True)),"fit_budget":k,
            "frontier_by_day_allowance":[list(fit(0,i)[:3]) for i in range(n+1)]}


def evaluate(rows,family,thresholds,inclusive):
    good=bad=0
    called,errors=set(),set()
    for day,room,score,wrong in rows:
        key="*" if family=="global" else day[5:7] if family=="month" else day[5:7]+":"+room
        cut=thresholds[key]
        if inclusive:
            certain=cut is not None and score<=Q(cut)
        else:
            certain=cut is None or score<Q(cut)
        if certain:
            called.add(day)
            if wrong:
                errors.add(day)
                bad += 1
            else:
                good += 1
    return {"declarations":good+bad,"correct_inside":good,"false_inside":bad,
            "days_with_declarations":len(called),"days_with_false_declarations":len(errors)}


def audit(plan,bound,original,extracted,result):
    _,groups,inherited,sources,columns=extracted
    peak={room:tuple(map(Q,card["coefficients"])) for room,card in original["fit"].items()}
    raw={year:{role:literal_table(p[role],cols) for role,cols in columns.items()} for year,p in sources.items()}
    lead=bound[0]["horizon_hours"]
    excursion=Q(bound[0]["excursion_K"])
    daily_limit=Q(bound[0]["daily_error_budget"])
    cal=canonical_scores(raw["year1"],groups["calibration"],lead,inherited,peak)
    test=canonical_scores(raw["year2"],groups["matched_transfer"],lead,inherited,peak)
    n1,n2=len(cal),len(test)
    k1=max(0,original["thresholds"]["endpoint"]["rank"]-1)
    k2=(daily_limit*n2).__floor__()
    require(result["calendar"]=={"calibration_days":n1,"matched_year2_days":n2,"calibration_budget":k1,"matched_year2_budget":k2},
            "same registered cohorts and empirical budgets")
    count=Counter()
    for j,arm in enumerate(ARMS):
        def flatten(index):
            return [(day,room,scores[j],actual>excursion) for day,series in index.items()
                    for room,actual,scores,_ in series]
        prior,evaluation=flatten(cal),flatten(test)
        historical=evaluate(evaluation,"global",{"*":original["thresholds"][arm]["strict_cutoff_K"]},False)
        require(historical==result["previous_matched_year2"][arm],"independent reproduction of strict-rank baseline")
        require(set(result["scores"][arm])==set(plan["families"]),"complete threshold-family comparison")
        for family in plan["families"]:
            card=result["scores"][arm][family]
            for rows,n,k,name in ((prior,n1,k1,"year1_selection"),(evaluation,n2,k2,"year2_diagnostic_selection")):
                solution=independent_family(rows,family,n,k)
                require(encode(solution)==encode(card[name]),"opposite frontier recurrence and all budget optima")
                att=solution["frontier_by_day_allowance"][k]
                fits=evaluate(rows,family,solution["thresholds_K"],True)
                require(att==[fits["correct_inside"],fits["false_inside"],fits["days_with_false_declarations"]],
                        "attaining group cutoffs")
                count["integer_budget_points_checked"]+=n+1
            holdout=evaluate(evaluation,family,card["year1_selection"]["thresholds_K"],True)
            diagnostic=evaluate(evaluation,family,card["year2_diagnostic_selection"]["thresholds_K"],True)
            require(holdout==card["matched_year2_transfer"] and diagnostic==card["year2_diagnostic_scores"] and
                    card["improves_correct_inside_under_daily_budget"]==(
                        holdout["correct_inside"]>result["previous_matched_year2"]["endpoint"]["correct_inside"] and
                        holdout["days_with_false_declarations"]<=k2),"independent frozen transfer and achieved criterion")
            count["frozen_transfer_policies_checked"]+=1
    return {"status":"PASS",**count,"literal_calibration_room_hours":sum(map(len,cal.values())),
            "literal_year2_room_hours":sum(map(len,test.values()))}


if __name__=="__main__":
    opts=cli()
    plan,bound,original,freeze=bind()
    marker=admission(freeze,opts.freeze_sha256)
    result=recorded(marker,opts.study_sha256)
    require(result["status"]=="PASS" and all(result[k]==v for k,v in marker.items()),
            "same first calendar-frontier outcome")
    sys.stdout.buffer.write(encode(audit(plan,bound,original,parent.extract(bound),result)|{"study_sha256":opts.study_sha256}))
