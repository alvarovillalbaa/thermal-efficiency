"""Independently recalculate the matched requests, card selection and scores."""

from bisect import bisect_left
from collections import defaultdict
from datetime import timedelta
from fractions import Fraction as Q
from functools import cache
from hashlib import sha256
from itertools import product
import json
import sys

from run_reuse import HERE, TRIGGER, admit, digest, encode, marker, need, read, verify

sys.path.insert(0,str(TRIGGER))
import audit_trigger as reference
sys.path.pop(0)


H = timedelta(hours=1)
SCALE = 10**6
METRICS = ("MAE_K","p95_K")


class Independent:
    def __init__(self,plan,bound):
        self.plan = plan
        self.parent,self.bound,calibration,_ = bound
        self.threshold = calibration["threshold_mK"]
        data, driver_fits = self.bound
        _, (_, self.radiant_plan,(memory,context,_),retained),_ = data
        self.rooms,_,self.schedule = reference.episodes(self.parent,self.bound)
        (self.decode,self.score,compile_model,self.interpolate,self.nearest,
         self.predict,self.axes,integer_card) = reference.libraries()
        match,self.raw = memory.source(context)
        need(match==self.rooms,"independent room roster")
        self.thermal = compile_model(retained["models"]["radiant"],(True,False))
        self.proxy_cards = [integer_card(driver_fits["coefficients"][room]["drivers_only"])
                            for room in self.rooms]
        self.limits = tuple(SCALE*v for v in self.radiant_plan["radiant_screen_degC"])
        self.delay = self.radiant_plan["origin_radiant_label_before_issue_hours"]*H
        self.grants = dict(zip(METRICS,map(Q,self.parent["margins_K"]),strict=True))
        self.parameters = {"driver":(Q(0),None)}
        for factor,cap in product(plan["retentions_per_hour"],plan["maximum_applied_correction_K"]):
            self.parameters[f"retention:{factor}/cap:{cap or 'none'}"] = Q(factor),None if cap is None else Q(cap)*SCALE

    def open(self,name):
        issues,periods,adaptive = self.schedule(name)
        thermal = self.radiant_plan
        measured = self.decode(thermal,"year1" if name=="train" else name)
        samples = {row[0]:row for row in self.interpolate(self.raw[name],Q(thermal["air_proxy_retention"]),
                                                         thermal["history_hours"])}
        def bound(v):
            return sorted((*self.limits,v))[1]

        @cache
        def driver(at):
            row = samples[at]
            earlier = samples[at-H]
            return tuple(bound(row[1][i]+self.nearest(sum(w*t for w,t in zip(v,self.axes(row,earlier,i),strict=True)),d))
                         for i,(v,d) in enumerate(self.proxy_cards))

        @cache
        def evaluate(at,values):
            row = samples[at]
            result = self.predict((*row[:4],values),self.thermal,Q(1),1)
            return tuple(x-y for x,y in zip(result,row[3],strict=True))

        def measure(at):
            all_values = measured.get(at-self.delay,(None,None))
            return tuple(self.nearest(v.numerator*SCALE,v.denominator)
                         if v is not None and self.limits[0]<=v*SCALE<=self.limits[1] else None
                         for v in all_values)

        def simulation(reads):
            requested = set(reads)
            history = [[],[]]
            for at in reads:
                if at not in samples or at-H not in samples:
                    continue
                for i,val in enumerate(measure(at)):
                    if val is not None:
                        history[i].append((at,val-driver(at)[i],val-samples[at][1][i]))
            clocks = [tuple(record[0] for record in log) for log in history]
            begin = {}
            for at in issues:
                newest = []
                for i,clock in enumerate(clocks):
                    n = bisect_left(clock,at)-1
                    if n<0 or at-clock[n]>self.plan["cache_max_age_h"]*H:
                        newest.append(None)
                    else:
                        newest.append((int((at-clock[n])//H),*history[i][n][1:]))
                begin[at] = newest

            def simulate(name,age_details=False):
                ledger = [[],[]]
                groups = [defaultdict(list),defaultdict(list)]
                for at,row in issues.items():
                    if at in requested or name=="driver":
                        errors = row[int(at in requested)]
                    else:
                        current = driver(at)
                        changed = list(current)
                        for i,saved in enumerate(begin[at]):
                            if saved is None:
                                continue
                            elapsed,innovation,gap = saved
                            if name=="copied_gap":
                                changed[i] = bound(samples[at][1][i]+gap)
                            else:
                                retain,cap = self.parameters[name]
                                delta = innovation * retain**elapsed
                                if cap is not None:
                                    delta = sorted((-cap,delta,cap))[1]
                                changed[i] = bound(current[i]+self.nearest(delta.numerator,delta.denominator))
                        errors = evaluate(at,tuple(changed))
                    for i,e in enumerate(errors):
                        ledger[i].append(e)
                        if age_details and at not in requested:
                            saved = begin[at][i]
                            key = "no_cache" if saved is None else str(saved[0])
                            groups[i][key].append(abs(e)-abs(row[0][i]))
                output = {"rooms":{r:self.score(ledger[i]) for i,r in enumerate(self.rooms)}}
                if age_details:
                    output["skipped_age"] = {r:{age:{"issues":len(v),
                        "mean_absolute_error_change_K":Q(sum(v),len(v)*SCALE)}
                        for age,v in groups[i].items()} for i,r in enumerate(self.rooms)}
                return output

            schedule = {"calendar_requests":len(reads),"scored_requests":len(requested&issues.keys()),
                        "request_sha256":sha256(b"".join(t.isoformat().encode()+b"\n" for t in reads)).hexdigest()}
            return schedule,simulate

        hourly = {r:self.score([row[1][i] for row in issues.values()]) for i,r in enumerate(self.rooms)}
        return issues,hourly,{str(key):{"trigger":simulation(adaptive(key,self.threshold)),
            **({} if name=="train" else {"fixed_first":simulation([x[0] for x in period])})}
            for key,period in periods.items()}


def difference(row,hourly):
    return {r:{metric:values[metric]-hourly[r][metric] for metric in METRICS} for r,values in row["rooms"].items()}


def peak(values):
    return {m:max(d[m] for v in values for d in v.values()) for m in METRICS}


def audit(plan,pin):
    verify(plan,pin)
    bound = admit(plan)
    model = Independent(plan,bound)
    scored = HERE/"results/study.json"
    selected = HERE/"results/calibration.json"
    card,record = read(selected),read(scored)
    need(read(HERE/"results/first-attempt.json")==marker(plan,pin) and
         record["freeze_sha256"]==card["freeze_sha256"]==pin and record["calibration_sha256"]==digest(selected),
         "same first capture and selection")
    train,hourly,phases = model.open("train")
    trials = []
    for name in model.parameters:
        fits = {p:arms["trigger"][1](name) for p,arms in phases.items()}
        adds = peak([difference(c,hourly) for c in fits.values()])
        loss = max(adds[k]/model.grants[k] for k in METRICS)
        total = sum(v["MAE_K"] for f in fits.values() for v in f["rooms"].values())
        trials.append({"card":name,"by_phase":fits,"worst_penalties_K":adds,"normalised_excess":loss,"sum_mae_K":total})
    chosen = min(trials,key=lambda x:(x["normalised_excess"],x["sum_mae_K"]))["card"]
    need(encode(card)==encode({"freeze_sha256":pin,"selected":chosen,"hourly":hourly,"trials":trials}) and
         record["selected"]==chosen,"independent complete calibration and selection")
    forecast_checks = len(train)*2*len(phases)*len(trials)
    panels,diagnostics = {},defaultdict(list)
    maxima = defaultdict(list)
    controls = defaultdict(list)
    for year in ("year1","year2"):
        tape,hourly,phases = model.open(year)
        need(not train.keys()&tape.keys(),"training and evaluation issues disjoint")
        out = {}
        for phase,layers in phases.items():
            out[phase] = {}
            for route,(schedule,simulation) in layers.items():
                selected_score = simulation(chosen,age_details=True)
                driver,gap = simulation("driver"),simulation("copied_gap")
                d = difference(selected_score,hourly)
                record0 = {"schedule":schedule,"selected":selected_score,"driver":driver,
                            "copied_gap":gap,"selected_penalties":d}
                maxima[route].append(d)
                forecast_checks += len(tape)*2*3
                if route=="trigger":
                    for name,c in (("driver",driver),("copied_gap",gap)):
                        controls[name].append(difference(c,hourly))
                    record0["sensitivity"] = {name:simulation(name) for name in model.parameters}
                    forecast_checks += len(tape)*2*len(model.parameters)
                    for name,c in record0["sensitivity"].items():
                        diagnostics[name].append(difference(c,hourly))
                out[phase][route] = record0
        panels[year] = {"hourly":hourly,"phases":out}
    worst = {k:peak(v) for k,v in diagnostics.items()}
    passing = [k for k,v in worst.items() if all(v[m]<=model.grants[m] for m in METRICS)]
    primary = {"selected_worst_penalties_K":{k:peak(v) for k,v in maxima.items()},
               "trigger_controls_worst_penalties_K":{k:peak(v) for k,v in controls.items()},
               "criterion_met":chosen in passing,"registered_cards_passing_in_retrospect":passing,
               "retrospective_worst_penalties_K":worst}
    need(encode(panels)==encode(record["scores"]) and encode(primary)==encode(record["primary"]),
         "independent request calendars, retained card and age scores")
    return {"status":"PASS","independent_thermal_error_roles":forecast_checks,
            "test_calendar_scores":8,"selected":chosen,"study_sha256":digest(scored)}


if __name__=="__main__":
    if len(sys.argv)!=2:
        raise SystemExit("Usage: python -B verify_reuse.py <freeze-sha256>")
    print(json.dumps(audit(read(HERE/"protocol.json"),sys.argv[1])))
