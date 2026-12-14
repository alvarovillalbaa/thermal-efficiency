"""Independently verify delay cohorts, exact fit optimality and every score."""

from datetime import timedelta
from fractions import Fraction as Q
from hashlib import sha256
import json
import sys

from run_delay import HERE, MEMORY, PARENT, bind, digest, encode, need, read

HOUR = timedelta(hours=1)


def matched(warm, joined, ages, lead, months):
    by_issue = {r[0]:r for r in warm}
    for issue,(row,sensor) in joined.items():
        if months is not None and issue.month not in months:
            continue
        chain = [by_issue.get(issue+k*HOUR) for k in range(-max(ages),lead)]
        prior = [joined.get(issue-k*HOUR) for k in ages]
        if None not in chain and None not in prior:
            yield row,sensor,prior,chain[-1][3]


def certificate(pairs,fit):
    m,b,average = (Q(fit[k]) for k in ("slope","intercept_micro","mean_gap_micro"))
    need(0<=m<=1,"legal correction slope")
    if len({x for x,_ in pairs})==1:
        need(m==0,"registered constant-regressor tie")
    error = [m*x+b-y for x,y in pairs]
    derivative = sum(x*e for (x,_),e in zip(pairs,error,strict=True))
    need(sum(error)==0 and average*len(pairs)==sum(y for _,y in pairs),
         "exact intercept and no-sensor mean")
    need(derivative>=0 if m==0 else derivative<=0 if m==1 else derivative==0,
         "one-dimensional least-squares optimality")
    return m,b,average


def main():
    plan = read(HERE/"protocol.json")
    outcome = read(HERE/"results/study.json")
    need(outcome["freeze_sha256"]==digest(HERE/"freeze.json"),"same frozen delay study")
    _,old,(parent,bound,_),base = bind(plan)
    sys.path.insert(0,str(PARENT))
    try:
        from audit_radiant import audit_join, decode, score
    finally:
        sys.path.pop(0)
    sys.path.insert(0,str(MEMORY))
    try:
        from audit import compile_model, interpolate, nearest, prediction
    finally:
        sys.path.pop(0)
    rooms,raw = parent.source(bound)
    r = Q(old["air_proxy_retention"])
    warm = {n:list(interpolate(data,r,old["history_hours"])) for n,data in raw.items()}
    sources = {key:decode(old,key) for key in ("year1","year2")}
    joint = {}
    for phase,rows in warm.items():
        joint[phase], disposition = audit_join(rows,sources["year2" if phase=="year2" else "year1"],old,nearest)
        need(disposition==base["origin_sensor_dispositions"][phase],"same origin screen")
    ages = plan["extra_delay_hours"]
    train = list(matched(warm["train"],joint["train"],ages,1,None))

    def roster(cases):
        return {"pairs":len(cases),"issue_sha256":sha256(encode([x[0][0].isoformat() for x in cases])).hexdigest()}

    need(outcome["training"]==roster(train),"exact aged training roster")
    need(set(outcome["calibration"])==set(map(str,ages)),"registered calibration ages")
    fits = []
    for j,age in enumerate(ages):
        fits.append([certificate([(previous[j][1][i]-previous[j][0][1][i],sensor[i]-row[1][i])
                                   for row,sensor,previous,_ in train],fit)
                     for i,fit in enumerate(outcome["calibration"][str(age)])])
    mean = tuple(nearest(fit[2].numerator,fit[2].denominator) for fit in fits[0])
    thermal = {k:compile_model(base["models"][k],(k=="radiant",False)) for k in ("base","radiant")}
    arm_count = air_count = input_count = 0
    deltas = {}
    for year in ("year1","year2"):
        deltas[year] = {}
        for h in plan["horizons_hours"]:
            reported = outcome["scores"][year][str(h)]
            cases = list(matched(warm[year],joint[year],ages,h,plan["utc_months"]))
            need({k:reported[k] for k in ("pairs","issue_sha256")}==roster(cases) and
                 reported["parent_pairs"]==base["scores"][year][str(h)]["pairs"],"paired aged issue clocks")
            labels = plan["common_arms"]+[f"{a}:{tag}" for a in ages for tag in plan["delay_arms"]]
            air_error = [{k:[] for k in labels} for _ in rooms]
            sensor_error = [{k:[] for k in labels if k not in ("persistence","base","timely_radiant")} for _ in rooms]
            for row,now,older,end in cases:
                air = row[1]
                candidates = {"timely_radiant":now,"mean_gap":tuple(t+g for t,g in zip(air,mean,strict=True))}
                for a,(then,sensor),coeff in zip(ages,older,fits,strict=True):
                    stale_delta = [reading-t for reading,t in zip(sensor,then[1],strict=True)]
                    reanchored = tuple(t+x for t,x in zip(air,stale_delta,strict=True))
                    corrected = [m*x+b for x,(m,b,_) in zip(stale_delta,coeff,strict=True)]
                    adapted = tuple(t+nearest(delta.numerator,delta.denominator) for t,delta in zip(air,corrected,strict=True))
                    candidates.update({f"{a}:stale_radiant":sensor,f"{a}:stale_gap":reanchored,f"{a}:adapted_gap":adapted})
                result = {"persistence":air,"base":prediction(row,thermal["base"],Q(1),h)}
                for label,inputs in candidates.items():
                    result[label] = prediction((*row[:4],inputs),thermal["radiant"],Q(1),h)
                for i in range(len(rooms)):
                    for label in air_error[i]:
                        air_error[i][label].append(result[label][i]-end[i])
                        air_count += 1
                    for label in sensor_error[i]:
                        sensor_error[i][label].append(candidates[label][i]-now[i])
                        input_count += 1
            for i,room in enumerate(rooms):
                room_report = reported["rooms"][room]
                all_air = {k:score(v) for k,v in air_error[i].items()}
                all_sensor = {k:score(v) for k,v in sensor_error[i].items()}
                expected = {
                    "common":{label:all_air[label] for label in plan["common_arms"]},
                    "delayed":{str(a):{k:all_air[f"{a}:{k}"] for k in plan["delay_arms"]} for a in ages},
                    "reconstruction":{"mean_gap":all_sensor["mean_gap"],"delayed":{
                        str(a):{k:all_sensor[f"{a}:{k}"] for k in plan["delay_arms"]} for a in ages}}
                }
                need(room_report==json.loads(encode(expected)),"independent score parity")
                if h==1:
                    deltas[year][room] = {label:all_air["1:adapted_gap"]["MAE_K"]-all_air[key]["MAE_K"]
                                          for label,key in (("stale_radiant","1:stale_radiant"),("mean_gap","mean_gap"))}
                arm_count += len(all_air)+len(all_sensor)
    met = all(v<0 for y in deltas.values() for room in y.values() for v in room.values())
    need(outcome["primary"]==json.loads(encode({"MAE_deltas_K":deltas,"criterion_met":met})),"same primary gate")
    print(json.dumps({"status":"PASS","calibration_certificates":sum(map(len,fits)),"endpoint_errors":air_count,
                      "sensor_errors":input_count,"score_blocks":arm_count}))


if __name__=="__main__":
    main()
