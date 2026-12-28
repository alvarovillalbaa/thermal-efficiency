"""Verify variable-feedback extrema by deferring receipt choices to issue hours."""

import argparse
from bisect import bisect_left
from functools import cache
from itertools import groupby, product
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
FAILED = HERE.with_name("nist-room-variable-feedback-v1")
sys.path.insert(0,str(FAILED))
import run_variable_delay as previous
from run_variable_delay import MEASURES,TAPE_BITS,claim,digest,encode,load,require

FREEZE = HERE / "freeze.json"
OUT = HERE / "results"
FILES = ("protocol.json","README.md","run_grouped_delay.py")
EMPTY = (0,0,())


def bind():
    plan = load(HERE / "protocol.json")
    failure = FAILED / "results/failure.json"
    require(digest(failure)==plan["first_failure_sha256"],"pinned first state-budget failure")
    keep = load(failure)
    old, caps, hour, context, prior, frozen = previous.bind()
    require(digest(FAILED / "freeze.json")==keep["freeze_sha256"] and load(FAILED / "freeze.json")==frozen
            and digest(FAILED / "results/first-attempt.json")==keep["first_attempt_sha256"]
            and not (FAILED / "results/study.json").exists(), "same failed first attempt and scientific question")
    method = {"study":plan["study"],"first_failure_sha256":plan["first_failure_sha256"],
              "dual_delay_receipt_sha256":old["dual_delay_receipt_sha256"],
              "files_sha256":{p:digest(HERE / p) for p in FILES}}
    return old | {"study":plan["study"]},caps,hour,context,prior,method


class Month:
    def __init__(self,rows,domains,cap,slots,limit):
        self.rows = rows
        self.groups = [tuple(i for i,_ in group)
                       for _,group in groupby(enumerate(rows),key=lambda p:p[1][0])]
        self.clock = [rows[group[0]][0] for group in self.groups]
        self.cap,self.slots,self.limit = cap,slots,limit
        self.delivery = []
        self.latest = []
        for _,_,bad,base in rows:
            low,high = domains["breach" if bad else "confirmation"]
            choices = {}
            for delay in range(low,high+1):
                choices.setdefault(bisect_left(self.clock,base+delay),delay)
            self.delivery.append(choices)
            self.latest.append(high)
        self.visited = 0
        self.solve = cache(self.solve)

    @staticmethod
    def token(event,delay):
        return (delay+1) << (TAPE_BITS*event)

    def tails(self,unresolved):
        return sum(self.token(j,self.latest[j]) for j,_ in unresolved)

    def settle(self,state,events):
        if state is None:
            return None
        past,spent,confirmed = state
        wrong = set(confirmed)
        for j in events:
            _,d,is_false,_ = self.rows[j]
            if is_false:
                spent += 1
                wrong.add(d)
        if past+len(wrong)==self.cap:
            return None
        return past,spent,tuple(sorted(wrong))

    def simplify(self,states,pending,day):
        output = [None if state is None else list(state) for state in states]
        keep = []
        code = 0
        for j,mask in pending:
            _,date,bad,_ = self.rows[j]
            for arm,state in enumerate(output):
                bit = 1 << arm
                if not mask & bit:
                    continue
                if state is None:
                    mask ^= bit
                elif date in state[2] and (arm==1 or bad):
                    mask ^= bit
                    if not arm:
                        state[1] += 1
            if mask:
                keep.append((j,mask))
            else:
                code |= self.token(j,self.latest[j])
        for arm,state in enumerate(output):
            if state is not None:
                live = {day} | {self.rows[j][1] for j,mask in keep if mask & (1 << arm)}
                isolated = set(state[2])-live
                state[0] += len(isolated)
                state[2] = tuple(d for d in state[2] if d in live)
        return tuple(None if state is None else tuple(state) for state in output),tuple(keep),code

    def permitted(self,state,pending,arm,day):
        if state is None:
            return False
        past,spent,known = state
        dates = [self.rows[j][1] for j,mask in pending if mask & (1 << arm)]
        if day in known or past+len(set(known).union(dates,[day]))>self.cap:
            return False
        return (dates.count(day)<self.slots if arm else spent+len(dates)<self.cap*self.slots)

    def branches(self,hour,pending):
        fixed,optional = [],[]
        for j,_ in pending:
            times = self.delivery[j]
            require(hour<=max(times),"overdue eligible report")
            if hour==max(times):
                fixed.append(j)
            elif hour in times:
                optional.append(j)
        for flags in product((False,True),repeat=len(optional)):
            yield set(fixed).union(j for j,take in zip(optional,flags,strict=True) if take)

    def solve(self,hour,states,pending):
        self.visited += 1
        require(self.visited<=self.limit,"registered monthly state budget with grouped decisions")
        if hour==len(self.groups) or all(state is None for state in states):
            return ((0,self.tails(pending)),)*len(MEASURES)
        group = self.groups[hour]
        day = self.rows[group[0]][1]
        best = None
        for released in self.branches(hour,pending):
            observed = tuple(self.settle(state,[j for j,mask in pending if j in released and mask & (1 << arm)])
                             for arm,state in enumerate(states))
            keep = tuple((j,mask) for j,mask in pending if j not in released)
            observed,keep,discard = self.simplify(observed,keep,day)
            tape = discard | sum(self.token(j,self.delivery[j][hour]) for j in released)
            correct = false = 0
            new = list(keep)
            for j in group:
                _,d,bad,_ = self.rows[j]
                code = sum(1 << arm for arm,state in enumerate(observed) if self.permitted(state,new,arm,d))
                if code:
                    new.append((j,code))
                delta = int(bool(code & 2))-int(bool(code & 1))
                correct += delta*(not bad)
                false += delta*bad
            suffix = self.solve(hour+1,observed,tuple(new))
            coords = (correct,-correct,false,-false)
            candidate = tuple((x+v,tape|tail) for x,(v,tail) in zip(coords,suffix,strict=True))
            best = candidate if best is None else tuple(min(a,b) for a,b in zip(best,candidate,strict=True))
        return best

    def extrema(self):
        best = self.solve(0,(EMPTY,EMPTY),())
        self.solve.cache_clear()
        return {"states":self.visited,"extrema":{k:{"delta":(-v if i%2 else v),"tape":code}
                                              for i,(k,(v,code)) in enumerate(zip(MEASURES,best,strict=True))}}


def grouped(rows,domains,cap,slots,limit):
    return Month(rows,domains,cap,slots,limit).extrema()


def compute(plan,caps,hour,context,prior,marker):
    batches = previous.qualified(plan,hour,context)
    baseline = prior["cards"][f"{plan['score']}:{plan['cutoffs']}"][plan["feedback"]]
    require(sum(map(len,batches.values()))==baseline["eligible"],"same frozen eligibility roster")
    cards = {}
    for arm,domains in plan["delay_classes_h"].items():
        months = {}
        for month,rows in batches.items():
            months[month] = grouped(rows,domains,caps["date_cap"],caps["per_day_slots"],plan["maximum_states_per_month"])
            print(f"{arm} {month}: {months[month]['states']} grouped states",file=sys.stderr,flush=True)
        deltas = {key:sum(m["extrema"][key]["delta"] for m in months.values()) for key in MEASURES}
        for a,b,shared,daily in baseline["grid"]:
            if domains["breach"][0]<=a<=domains["breach"][1] and domains["confirmation"][0]<=b<=domains["confirmation"][1]:
                require(deltas["min_correct"]<=daily[0]-shared[0]<=deltas["max_correct"]
                        and deltas["min_false"]<=daily[1]-shared[1]<=deltas["max_false"],
                        "variable delay includes all constant delay outcomes")
        cards[arm] = {"extrema_daily_minus_shared":deltas,"months":months}
    return marker | {"eligible_by_month":{m:len(rows) for m,rows in batches.items()},"cards":cards}


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action",choices=("seal","capture","replay","audit"))
    cli.add_argument("--freeze-sha256")
    cli.add_argument("--study-sha256")
    args=cli.parse_args()
    plan,caps,hour,context,prior,method=bind()
    if args.action=="seal":
        require(not OUT.exists() and not FREEZE.exists(),"fresh grouped-clock study")
        claim(FREEZE,method)
        print(digest(FREEZE))
        return
    require(digest(FREEZE)==args.freeze_sha256 and load(FREEZE)==method,"pinned grouped-clock method")
    marker={"study":plan["study"],"freeze_sha256":args.freeze_sha256}
    first,result=OUT/"first-attempt.json",OUT/"study.json"
    if args.action=="capture":
        OUT.mkdir()
        claim(first,marker)
        claim(result,compute(plan,caps,hour,context,prior,marker))
        print(digest(result))
        return
    require(load(first)==marker and digest(result)==args.study_sha256,"pinned first grouped-clock outcome")
    if args.action=="replay":
        require(result.read_bytes()==encode(compute(plan,caps,hour,context,prior,marker)),
                "byte-identical grouped-clock replay")
        print(args.study_sha256)
    else:
        from audit_variable_delay import audit
        report=audit(plan,caps,hour,context,prior,load(result),marker)
        sys.stdout.buffer.write(encode(report | marker | {"study_sha256":args.study_sha256}))


if __name__=="__main__":
    main()
