"""Freeze, capture and replay fixed-age radiant-sensor forecasts."""

import argparse
from fractions import Fraction as Q
from hashlib import sha256
import json
from pathlib import Path
import sys

from delay import fit_gap, gap, sensor_estimates, windows

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
PARENT = HERE.with_name("nist-room-radiant-v1")
MEMORY = HERE.with_name("nist-room-thermal-memory-v1")
RECEIPT = OWNER/"docs/results/2026/11-26/nist-room-radiant-verification.json"
FILES = ("README.md","protocol.json","run_delay.py","delay.py","audit_delay.py","tests/test_delay.py")


def need(ok,msg):
    if not ok:
        raise ValueError(msg)


def read(path):
    return json.loads(path.read_bytes())


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def encode(r):
    return (json.dumps(r,default=str,sort_keys=True,separators=(",",":"),allow_nan=False)+"\n").encode()


def bind(plan):
    need(digest(RECEIPT)==plan["parent_receipt_sha256"],"pinned radiant receipt")
    receipt = read(RECEIPT)
    need(receipt["status"]=="PASS" and receipt["source"]["dataset"]==plan["dataset"],"same NIST source")
    for f,pin in receipt["files_sha256"].items():
        need(digest(OWNER/f)==pin,f"unchanged radiant result {f}")
    for f,pin in read(PARENT/"freeze.json")["files_sha256"].items():
        need(digest(PARENT/f)==pin,f"unchanged radiant method {f}")
    parent_plan = read(PARENT/"protocol.json")
    need(all(plan[k]==parent_plan[k] for k in ("horizons_hours","utc_months")),"inherited lead and season")
    sys.path.insert(0,str(PARENT))
    try:
        import run_radiant as parent
        old_source = parent.bind(parent_plan)
    finally:
        sys.path.pop(0)
    return parent,parent_plan,old_source,read(PARENT/"results/study.json")


def issue_hash(cases):
    return sha256(encode([c[0].issue.isoformat() for c in cases])).hexdigest()


def calibrate(cases,ages):
    estimates = {}
    for age in ages:
        rows = [(gap(older[age][0].start,older[age][1]),gap(row.start,now))
                for row,now,older,_ in cases]
        estimates[age] = [fit_gap([(x[i],y[i]) for x,y in rows]) for i in range(2)]
    return estimates


def evaluate(cases, models, fitted, ages, lead, rooms, metric):
    from memory import encode_weights, forecast

    common_names = ("persistence","base","timely_radiant","mean_gap")
    delay_names = ("stale_radiant","stale_gap","adapted_gap")
    estimates = {k:[[],[]] for k in ("mean_gap",*(f"{a}:{k}" for a in ages for k in delay_names))}
    air_errors = {k:[[],[]] for k in (*common_names,*(f"{a}:{k}" for a in ages for k in delay_names))}
    weights = {k:encode_weights(m["coefficients"]) for k,m in models.items()}
    mean = [round(c["mean_gap_micro"]) for c in fitted[ages[0]]]

    def predict(row,sensor):
        return forecast(row._replace(history=sensor),models["radiant"],Q(1),lead,weights["radiant"])

    for row,now,older,target in cases:
        inputs = {"mean_gap":tuple(t+v for t,v in zip(row.start,mean,strict=True))}
        for age in ages:
            past,past_sensor = older[age]
            inputs.update({f"{age}:{k}":v for k,v in sensor_estimates(row.start,past.start,past_sensor,fitted[age]).items()})
        predicted = {"persistence":row.start,
                     "base":forecast(row,models["base"],Q(1),lead,weights["base"]),
                     "timely_radiant":predict(row,now)}
        predicted.update({k:predict(row,v) for k,v in inputs.items()})
        for room in range(len(rooms)):
            for k,v in inputs.items():
                estimates[k][room].append(v[room]-now[room])
            for k,v in predicted.items():
                air_errors[k][room].append(v[room]-target[room])
    return {room:{"common":{k:metric(air_errors[k][i]) for k in common_names},
                  "delayed":{str(a):{k:metric(air_errors[f"{a}:{k}"][i]) for k in delay_names} for a in ages},
                  "reconstruction":{"mean_gap":metric(estimates["mean_gap"][i]),"delayed":{
                         str(a):{k:metric(estimates[f"{a}:{k}"][i]) for k in delay_names} for a in ages}}}
            for i,room in enumerate(rooms)}


def analyze(plan,source,pin):
    from memory import admit

    parent,design,old_source,reference = source
    memory,inputs,_ = old_source
    rooms,periods = memory.source(inputs)
    need(list(rooms)==design["room_order"],"registered room order")
    sys.path.insert(0,str(PARENT))
    try:
        from radiant import metrics, origins
    finally:
        sys.path.pop(0)
    raw = {year:parent.table(design,year) for year in ("year1","year2")}
    r = Q(design["air_proxy_retention"])
    tape,available = {},{}
    for name,rows in periods.items():
        warm = list(admit(rows,r,design["history_hours"]))
        tape[name] = {row.issue:row for row in warm}
        available[name], disposition = origins(warm,raw["year2" if name=="year2" else "year1"],design)
        need(disposition==reference["origin_sensor_dispositions"][name],"same original radiant screening")
    ages = plan["extra_delay_hours"]
    train = list(windows(tape["train"],available["train"],ages,1))
    fitted = calibrate(train,ages)
    models = {name:{**reference["models"][name],"coefficients":list(map(Q,reference["models"][name]["coefficients"]))}
              for name in ("base","radiant")}
    out,deltas = {},{}
    for year in ("year1","year2"):
        out[year] = {}
        for lead in plan["horizons_hours"]:
            cases = list(windows(tape[year],available[year],ages,lead,plan["utc_months"]))
            need(bool(cases),"nonempty complete matched issue roster")
            scores = evaluate(cases,models,fitted,ages,lead,rooms,metrics)
            out[year][str(lead)] = {"pairs":len(cases),"parent_pairs":reference["scores"][year][str(lead)]["pairs"],
                                  "issue_sha256":issue_hash(cases),"rooms":scores}
            if lead==1:
                deltas[year] = {room:{k:card["delayed"]["1"]["adapted_gap"]["MAE_K"]-v for k,v in (
                    ("stale_radiant",card["delayed"]["1"]["stale_radiant"]["MAE_K"]),
                    ("mean_gap",card["common"]["mean_gap"]["MAE_K"]))} for room,card in scores.items()}
    return {"study":plan["study"],"freeze_sha256":pin,"training":{"pairs":len(train),"issue_sha256":issue_hash(train)},
            "calibration":fitted,"scores":out,"primary":{"MAE_deltas_K":deltas,
                 "criterion_met":all(v<0 for y in deltas.values() for room in y.values() for v in room.values())}}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action",choices=("freeze","capture","replay"))
    parser.add_argument("--freeze-sha256")
    args = parser.parse_args()
    plan = read(HERE/"protocol.json")
    bound = bind(plan)
    path = HERE/"freeze.json"
    manifest = {"study":plan["study"],"before_first_radiant_delay_fit":True,
                "files_sha256":{f:digest(HERE/f) for f in FILES}}

    def store(file,data):
        body = encode(data)
        if args.action=="replay":
            need(file.read_bytes()==body,f"exact replay {file.name}")
        else:
            with file.open("xb") as stream:
                stream.write(body)

    if args.action=="freeze":
        store(path,manifest)
        print(digest(path))
        return
    pin = args.freeze_sha256
    need(pin==digest(path) and read(path)==manifest,"external pin and unchanged delay protocol")
    results = HERE/"results"
    if args.action=="capture":
        results.mkdir()
    store(results/"first-attempt.json",{"exclusive":True,"freeze_sha256":pin})
    report = analyze(plan,bound,pin)
    store(results/"study.json",report)
    print(json.dumps({"status":"PASS","criterion_met":report["primary"]["criterion_met"],
                      "study_sha256":digest(results/"study.json")}))


if __name__=="__main__":
    main()
