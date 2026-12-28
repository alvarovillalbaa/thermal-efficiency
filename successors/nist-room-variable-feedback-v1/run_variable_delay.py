"""Compute exact paired replay extrema over call-varying feedback delays."""

import argparse
from bisect import bisect_left
from collections import defaultdict
from functools import cache
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
PARENT = HERE.with_name("nist-room-dual-feedback-delay-v1")
sys.path.insert(0,str(PARENT))
import run_dual_delay as constant
from run_dual_delay import claim, digest, encode, load, require

RECEIPT = OWNER / "docs/results/2026/12-02/nist-room-dual-feedback-delay-verification.json"
FREEZE = HERE / "freeze.json"
OUT = HERE / "results"
FILES = ("protocol.json","README.md","run_variable_delay.py","audit_variable_delay.py")
EMPTY = (0,0,(),())
MEASURES = ("min_correct","max_correct","min_false","max_false")
TAPE_BITS = 5


def bind():
    plan = load(HERE / "protocol.json")
    require(digest(RECEIPT)==plan["dual_delay_receipt_sha256"],"pinned dual-delay receipt")
    receipt = load(RECEIPT)
    require(receipt["status"]==receipt["independent_audit"]["status"]=="PASS"
            and all(digest(OWNER / p)==h for p,h in receipt["files_sha256"].items()),"verified prior sources")
    old_plan, hour_plan, context, _, old_method = constant.bind()
    result = PARENT / "results/study.json"
    require(load(PARENT / "freeze.json")==old_method and digest(PARENT / "freeze.json")==receipt["freeze_sha256"]
            and digest(result)==receipt["study_sha256"],"pinned constant-delay study")
    method = {"study":plan["study"],"dual_delay_receipt_sha256":plan["dual_delay_receipt_sha256"],
              "files_sha256":{p:digest(HERE / p) for p in FILES}}
    return plan,old_plan,hour_plan,context,load(result),method


def settle(state, index, day, date_cap):
    if state is None:
        return None
    past, spent, confirmed, pending = state
    wrong = set(confirmed)
    future = []
    for due, target, bad in pending:
        if due > index:
            future.append((due,target,bad))
        elif bad:
            spent += 1
            wrong.add(target)
    # Earlier target dates with no future reports can never re-enter this state.
    live = {d for _,d,_ in future} | {day}
    past += len(wrong-live)
    confirmed = tuple(sorted(wrong & live))
    if past+len(confirmed) == date_cap:
        return None
    return past,spent,confirmed,tuple(future)


def can_admit(state,day,daily,date_cap,slots):
    if state is None:
        return False
    past,spent,wrong,pending = state
    held = {d for _,d,_ in pending}
    if day in wrong or past+len(set(wrong) | held | {day}) > date_cap:
        return False
    return (sum(d==day for _,d,_ in pending) < slots if daily else spent+len(pending) < date_cap*slots)


def add(state, event):
    past,spent,wrong,pending = state
    return past,spent,wrong,tuple(sorted((*pending,event)))


def options(rows,slot,domains):
    issue,_,bad,base = rows[slot]
    delay_min,delay_max = domains["breach" if bad else "confirmation"]
    issues = [r[0] for r in rows]
    require(issue < base and 0 <= delay_min <= delay_max < (1 << TAPE_BITS)-1,"valid receipt clock and tape encoding")
    out = {}
    for delay in range(delay_min,delay_max+1):
        index = bisect_left(issues,base+delay)
        out.setdefault(index,delay)
    return tuple(out.items())


def extremes(rows, domains, date_cap, slots, limit):
    choices = tuple(options(rows,i,domains) for i in range(len(rows)))
    visited = 0

    @cache
    def solve(i,shared,daily):
        nonlocal visited
        visited += 1
        require(visited <= limit,"registered monthly state budget")
        if i == len(rows) or shared is daily is None:
            return ((0,0),)*len(MEASURES)
        _,day,bad,_ = rows[i]
        a = can_admit(shared,day,False,date_cap,slots)
        b = can_admit(daily,day,True,date_cap,slots)
        increment = int(b)-int(a)
        reward = (0,0,increment,-increment) if bad else (increment,-increment,0,0)
        following_day = rows[i+1][1] if i+1 < len(rows) else day
        best = None
        for due,delay in choices[i] if a or b else ((-1,-1),):
            event = due,day,bad
            sa = settle(add(shared,event) if a else shared,i+1,following_day,date_cap)
            sb = settle(add(daily,event) if b else daily,i+1,following_day,date_cap)
            suffix = solve(i+1,sa,sb)
            token = (delay+1) << (TAPE_BITS*i)
            values = tuple((inc+v,token | code) for inc,(v,code) in zip(reward,suffix,strict=True))
            best = values if best is None else tuple(min(a,b) for a,b in zip(best,values,strict=True))
        return best

    values = solve(0,EMPTY,EMPTY)
    solve.cache_clear()
    return {"states":visited, "extrema":{key:{"delta":(-v if i%2 else v),"tape":code}
                                        for i,(key,(v,code)) in enumerate(zip(MEASURES,values,strict=True))}}


def qualified(plan,hour_plan,context):
    _,_,_,pooled,separate = context
    archived = constant.parent.read_calls(hour_plan,constant.parent.parent.extract(context))
    thresholds = constant.parent.parent.cutoffs(pooled,separate,plan["score"],plan["cutoffs"])
    batches = defaultdict(list)
    for call,scores in archived:
        target = call.target
        level = thresholds[f"{target.month:02d}:{call.room}"]
        if level is None or scores[plan["score"]] > level:
            continue
        require(call.issue.minute==call.issue.second==call.issue.microsecond==0
                and call.issue.utcoffset().total_seconds()==0 and target==call.issue+12*constant.HOUR,
                "integral UTC issue times and fixed horizon")
        issue = call.issue.toordinal()*24+call.issue.hour
        bad = call.crossing is not None
        batches[target.strftime("%Y-%m")].append((issue,target.day,bad,issue+(call.crossing if bad else 12)))
    return batches


def compute(plan, old_plan, hour_plan, context, prior, marker):
    batches = qualified(plan,hour_plan,context)
    previous = prior["cards"][f"{plan['score']}:{plan['cutoffs']}"][plan["feedback"]]
    require(sum(map(len,batches.values()))==previous["eligible"],"same frozen eligibility roster")
    date_cap,slots = old_plan["date_cap"],old_plan["per_day_slots"]
    cards = {}
    for name,rules in plan["delay_classes_h"].items():
        months = {key:extremes(rows,rules,date_cap,slots,plan["maximum_states_per_month"])
                  for key,rows in batches.items()}
        deltas = {key:sum(m["extrema"][key]["delta"] for m in months.values()) for key in MEASURES}
        for a,b,shared,daily in previous["grid"]:
            if rules["breach"][0] <= a <= rules["breach"][1] and rules["confirmation"][0] <= b <= rules["confirmation"][1]:
                require(deltas["min_correct"] <= daily[0]-shared[0] <= deltas["max_correct"]
                        and deltas["min_false"] <= daily[1]-shared[1] <= deltas["max_false"],
                        "variable delay includes all constant delay outcomes")
        cards[name] = {"extrema_daily_minus_shared":deltas,"months":months}
    return marker | {"eligible_by_month":{m:len(rows) for m,rows in batches.items()},"cards":cards}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action",choices=("seal","capture","replay","audit"))
    cli.add_argument("--freeze-sha256")
    cli.add_argument("--study-sha256")
    args = cli.parse_args()
    plan,old_plan,hour_plan,context,prior,method = bind()
    if args.action == "seal":
        require(not OUT.exists() and not FREEZE.exists(),"fresh variable delay study")
        claim(FREEZE,method)
        print(digest(FREEZE))
        return
    require(digest(FREEZE)==args.freeze_sha256 and load(FREEZE)==method,"pinned variable delay method")
    marker = {"study":plan["study"],"freeze_sha256":args.freeze_sha256}
    first,result = OUT / "first-attempt.json",OUT / "study.json"
    if args.action == "capture":
        OUT.mkdir()
        claim(first,marker)
        claim(result,compute(plan,old_plan,hour_plan,context,prior,marker))
        print(digest(result))
        return
    require(load(first)==marker and digest(result)==args.study_sha256,"pinned first variable delay result")
    if args.action == "replay":
        require(result.read_bytes()==encode(compute(plan,old_plan,hour_plan,context,prior,marker)),
                "byte-identical variable delay replay")
        print(args.study_sha256)
    else:
        from audit_variable_delay import audit
        checked = audit(plan,old_plan,hour_plan,context,prior,load(result),marker)
        sys.stdout.buffer.write(encode(checked | marker | {"study_sha256":args.study_sha256}))


if __name__ == "__main__":
    main()
