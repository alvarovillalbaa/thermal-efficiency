"""Freeze and replay causal reuse of measured radiant residuals."""

import argparse
from fractions import Fraction as Q
from functools import cache
from hashlib import sha256
import json
from pathlib import Path
import sys

from reuse import HOUR, METRICS, cards, observations, penalties, scores, worst


HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
TRIGGER = HERE.with_name("nist-room-radiant-trigger-v1")
TRIGGER_RECEIPT = OWNER/"docs/results/2026/11-26/nist-room-radiant-trigger-verification.json"
SHARED_RECEIPT = OWNER/"docs/results/2026/11-26/nist-room-radiant-shared-verification.json"
METHOD = ("README.md","protocol.json","deviation.json","reuse.py","run_reuse.py","verify_reuse.py","tests/test_reuse.py")
sys.path.insert(0,str(TRIGGER))
import run_trigger as previous
from run_trigger import digest, encode, need, read
sys.path.pop(0)


def admit(plan):
    old = HERE.with_name("nist-room-radiant-innovation-v1")
    deviation = read(HERE/"deviation.json")
    failure = read(old/"results/first-attempt-failure.json")
    need(digest(old/"freeze.json")==deviation["retained_failed_freeze_sha256"]==failure["freeze_sha256"] and
         digest(old/"results/first-attempt.json")==deviation["retained_first_attempt_sha256"]==failure["first_attempt_sha256"],
         "unchanged original failure")
    for p,pin in read(old/"freeze.json")["files_sha256"].items():
        need(digest(old/p)==pin,f"unchanged failed method {p}")
    need(read(old/"protocol.json")|{"study":plan["study"]}==plan and
         not (old/"results/calibration.json").exists() and not (old/"results/study.json").exists(),
         "same protocol and no predecessor scores")
    need(digest(TRIGGER_RECEIPT)==plan["trigger_receipt_sha256"] and
         digest(SHARED_RECEIPT)==plan["shared_receipt_sha256"],"pinned trigger and hindsight studies")
    trigger,shared = read(TRIGGER_RECEIPT),read(SHARED_RECEIPT)
    need(trigger["status"]==shared["status"]=="PASS" and
         shared["source"]["trigger_receipt_sha256"]==plan["trigger_receipt_sha256"],"shared source roster")
    for receipt in (trigger,shared):
        for p,pin in receipt["files_sha256"].items():
            need(digest(OWNER/p)==pin,f"unchanged ancestor evidence {p}")
    parent_plan = read(TRIGGER/"protocol.json")
    previous.frozen(parent_plan,trigger["freeze_sha256"])
    bound,_ = previous.bind(parent_plan)
    parent_cal = read(TRIGGER/"results/calibration.json")
    earlier = read(TRIGGER/"results/study.json")
    need(parent_cal["threshold_mK"]==earlier["threshold_mK"] and
         plan["cache_max_age_h"]==parent_plan["cache_max_age_h"],"same request threshold and cache expiration")
    return parent_plan,bound,parent_cal,earlier


class Evaluation:
    def __init__(self, plan, bound):
        inherited, data, self.calibration, self.earlier = bound
        self.plan = plan
        self.model = previous.RoomModel(inherited,data)
        self.rooms = self.model.rooms
        self.limits = self.model.bounds
        self.margins = dict(zip(METRICS,map(Q,inherited["margins_K"]),strict=True))

    def episode(self,name):
        model = self.model
        issues,calendar,risk,lookup = model.period(name)
        tape = model.tapes[name]
        sensor_name = "year1" if name=="train" else name
        sensors = model.radiant.table(model.radiant_plan,sensor_name)
        need(sha256(encode([t.isoformat() for t in issues])).hexdigest()==(
            self.calibration if name=="train" else self.earlier["scores"][name])["issue_sha256"],
            "same inherited issue roster")

        @cache
        def state(issue):
            now,prev = tape.get(issue),tape.get(issue-HOUR)
            if now is None or prev is None:
                return None
            proxy = tuple(previous.parent.estimate(now.start[i],previous.parent.features(now,prev,i),w,
                                                    self.limits)[0] for i,w in enumerate(model.proxies))
            return proxy,now.start

        def sample(t):
            return tuple(previous.reading(sensors,t,model.offset,model.limits,i)[0] for i in range(len(self.rooms)))

        @cache
        def forecast(t,values):
            row = tape[t]._replace(history=values)
            out = model.forecast(row,model.card,Q(1),1,model.coefficients)
            return tuple(a-b for a,b in zip(out,row.target,strict=True))

        hourly = previous.stats_for(issues,issues,self.rooms)
        plans = {}
        for phase,blocks in calendar.items():
            trigger = list(previous.requests(blocks,self.calibration["threshold_mK"]*1000,risk,lookup))
            controls = (self.calibration["trials"][self.model.plan["threshold_mK"].index(self.calibration["threshold_mK"])]
                        if name=="train" else self.earlier["scores"][name])
            orig = (controls["phases"][str(phase)] if name=="train" else controls["phases"][str(phase)]["selected"])
            need(previous.action_digest(trigger)==orig["request_sha256"],"exact predecessor request schedule")
            choices = {"trigger":trigger}
            if name!="train":
                choices["fixed_first"] = [a for a,_ in blocks]
            plans[str(phase)] = {}
            for key,times in choices.items():
                need(len(times)==len(set(times))==len(blocks) and all(t in pair for t,pair in zip(times,blocks,strict=True)),
                     "one request per inherited block")
                frames = list(observations(blocks,set(times),issues,state,sample,self.plan["cache_max_age_h"]))
                need(len(frames)==len(issues),"all issued states")
                schedule = {"calendar_requests":len(times),"scored_requests":sum(r[1] for r in frames),
                            "request_sha256":previous.action_digest(times)}
                reference = orig if key=="trigger" else self.earlier["scores"][name]["phases"][str(phase)]["first"]
                anchor = scores(frames,("driver",Q(0),None),forecast,self.limits,self.rooms)
                need(encode(anchor["rooms"])==encode(reference["rooms"]) and
                     schedule["scored_requests"]==reference["requests_on_scored_issues"] and
                     schedule["request_sha256"]==reference["request_sha256"],"exact matched driver and request controls")
                plans[str(phase)][key] = frames,schedule
        return hourly,plans,forecast


def select(plan, evaluation, pin):
    hourly,paths,forecast = evaluation.episode("train")
    trials = []
    for card in cards(plan):
        metrics = {parity:scores(path["trigger"][0],card,forecast,evaluation.limits,evaluation.rooms)
                   for parity,path in paths.items()}
        extremes = worst(penalties(record,hourly) for record in metrics.values())
        trials.append({"card":card[0],"by_phase":metrics,"worst_penalties_K":extremes,
                       "normalised_excess":max(extremes[k]/evaluation.margins[k] for k in METRICS),
                       "sum_mae_K":sum(r["MAE_K"] for p in metrics.values() for r in p["rooms"].values())})
    best = min(trials,key=lambda s:(s["normalised_excess"],s["sum_mae_K"]))
    return {"freeze_sha256":pin,"selected":best["card"],"hourly":hourly,"trials":trials}


def test(plan, evaluation, selection, pin, selection_pin):
    all_cards = list(cards(plan))
    chosen = next(card for card in all_cards if card[0]==selection["selected"])
    years = {}
    variants = {c[0]:[] for c in all_cards}
    for year in ("year1","year2"):
        hourly,routes,predict = evaluation.episode(year)
        phases = {}
        for parity,entry in routes.items():
            out = {}
            for route,(frames,schedule) in entry.items():
                corrected = scores(frames,chosen,predict,evaluation.limits,evaluation.rooms,by_age=True)
                copied = scores(frames,"copied_gap",predict,evaluation.limits,evaluation.rooms)
                driver = scores(frames,all_cards[0],predict,evaluation.limits,evaluation.rooms)
                item = {"schedule":schedule,"selected":corrected,"copied_gap":copied,"driver":driver,
                        "selected_penalties":penalties(corrected,hourly)}
                if route=="trigger":
                    values = {card[0]:scores(frames,card,predict,evaluation.limits,evaluation.rooms) for card in all_cards}
                    for key,metrics in values.items():
                        variants[key].append(penalties(metrics,hourly))
                    item["sensitivity"] = values
                out[route] = item
            phases[parity] = out
        years[year] = {"hourly":hourly,"phases":phases}
    selected_worst = {route:worst(phase[route]["selected_penalties"]
                                  for year in years.values() for phase in year["phases"].values())
                      for route in ("trigger","fixed_first")}
    control_worst = {tag:worst(penalties(phase["trigger"][tag],year["hourly"])
                                  for year in years.values() for phase in year["phases"].values())
                     for tag in ("driver","copied_gap")}
    observed = {key:worst(results) for key,results in variants.items()}
    passing = [key for key,values in observed.items() if all(values[k]<=evaluation.margins[k] for k in METRICS)]
    primary = {"selected_worst_penalties_K":selected_worst,"trigger_controls_worst_penalties_K":control_worst,
               "criterion_met":chosen[0] in passing,"registered_cards_passing_in_retrospect":passing,
               "retrospective_worst_penalties_K":observed}
    return {"study":plan["study"],"freeze_sha256":pin,"calibration_sha256":selection_pin,
            "selected":chosen[0],"scores":years,"primary":primary}


def manifest(plan):
    return {"study":plan["study"],"before_first_innovation_card":True,"files_sha256":{p:digest(HERE/p) for p in METHOD}}


def verify(plan,pin):
    p = HERE/"freeze.json"
    need(digest(p)==pin and read(p)==manifest(plan),"external pin and unchanged innovation method")


def marker(plan,pin):
    return {"study":plan["study"],"exclusive":True,"freeze_sha256":pin}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action",choices=("freeze","capture","replay"))
    parser.add_argument("--freeze-sha256")
    args = parser.parse_args()
    plan = read(HERE/"protocol.json")
    bound = admit(plan)

    def save(path,value):
        body = encode(value)
        if args.action=="replay":
            need(path.read_bytes()==body,f"exact {path.name} replay")
        else:
            with path.open("xb") as f:
                f.write(body)
        return sha256(body).hexdigest()

    if args.action=="freeze":
        print(save(HERE/"freeze.json",manifest(plan)))
        return
    pin = args.freeze_sha256
    verify(plan,pin)
    folder = HERE/"results"
    if args.action=="capture":
        folder.mkdir()
    save(folder/"first-attempt.json",marker(plan,pin))
    evaluate = Evaluation(plan,bound)
    selected = select(plan,evaluate,pin)
    selected_pin = save(folder/"calibration.json",selected)
    print(json.dumps({"status":"PASS","study_sha256":save(folder/"study.json",test(plan,evaluate,selected,pin,selected_pin))}))


if __name__=="__main__":
    main()
