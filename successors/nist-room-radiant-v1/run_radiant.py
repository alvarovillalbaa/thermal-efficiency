"""Bind NIST radiant records, fit on common origins and replay both years."""

import argparse
from collections import Counter
import csv
from datetime import datetime, timezone
from fractions import Fraction as Q
from hashlib import sha256
import importlib.util
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
PARENT = HERE.with_name("nist-room-thermal-memory-v1")
RECEIPT = OWNER/"docs/results/2026/11-26/nist-room-thermal-memory-verification.json"
FILES = ("README.md","protocol.json","run_radiant.py","radiant.py","audit_radiant.py","tests/test_radiant.py")


def need(predicate, message):
    if not predicate:
        raise ValueError(message)


def read(path):
    return json.loads(path.read_bytes())


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def encode(obj):
    return (json.dumps(obj,default=str,sort_keys=True,separators=(",",":"),allow_nan=False)+"\n").encode()


def bind(plan):
    need(digest(RECEIPT)==plan["parent_receipt_sha256"], "pinned thermal-memory receipt")
    receipt = read(RECEIPT)
    need(receipt["status"]=="PASS" and receipt["source"]["dataset"]==plan["dataset"],"same archive")
    for name,pin in receipt["files_sha256"].items():
        need(digest(OWNER/name)==pin,f"unchanged memory evidence {name}")
    for name,pin in read(PARENT/"freeze.json")["files_sha256"].items():
        need(digest(PARENT/name)==pin,f"unchanged memory method {name}")
    for sources in plan["source_files"].values():
        for name,pin in sources.values():
            need(digest(OWNER/name)==pin,f"pinned radiant source {name}")
    parent = read(PARENT/"protocol.json")
    baseline = read(PARENT/"results/study.json")
    need(plan["air_proxy_retention"]==baseline["selected_retention"] and
         all(plan[k]==parent[p] for k,p in (("history_hours","history_hours"),("utc_months","utc_months"),
                                           ("horizons_hours","evaluation_horizons_hours"))), "same warmup and scored clock")
    method = importlib.util.spec_from_file_location("thermal_memory_parent",PARENT/"study.py")
    module = importlib.util.module_from_spec(method)
    sys.path.insert(0,str(PARENT))
    try:
        method.loader.exec_module(module)
    finally:
        sys.path.pop(0)
    return module,module.bind(parent),baseline


def table(plan, year):
    files = plan["source_files"][year]
    columns = plan["radiant_columns"]
    with (OWNER/files["metadata"][0]).open(newline="") as stream:
        fields = {r[""]:r for r in csv.DictReader(stream)}
    for col in columns:
        row = fields[col]
        need((row["Units"],row["Aggregation_Method"],row["Parameter"])==("degrees C","Average","Temp_Rad"),
             "hourly radiant-sensor temperatures in degrees C")
    with (OWNER/files["indoor"][0]).open(newline="",encoding="utf-8-sig") as stream:
        reader = csv.DictReader(stream)
        need(len(reader.fieldnames)==len(set(reader.fieldnames)),"unique source headings")
        result = {}
        prior = None
        for row in reader:
            local = datetime.fromisoformat(row["Timestamp"])
            need(local.utcoffset() is not None,"explicit source time offset")
            key = local.astimezone(timezone.utc)
            need(prior is None or key > prior,"strictly increasing source instants")
            values = [row[k].strip() for k in columns]
            result[key] = tuple(Q(x) if x.lower() not in ("","na","nan","inf","+inf","-inf") else None for x in values)
            prior = key
    return result


def analyze(plan, bound, pin):
    from memory import admit, fit
    from radiant import evaluate, match_issues, origins

    parent, inputs, baseline = bound
    rooms, periods = parent.source(inputs)
    need(list(rooms)==plan["room_order"],"sensor order follows room order")
    retention = Q(plan["air_proxy_retention"])
    observations = {year:table(plan,year) for year in ("year1","year2")}
    warm, selected, disposition = {}, {}, {}
    for name, raw in periods.items():
        warm[name] = list(admit(raw,retention,plan["history_hours"]))
        need(baseline["warm_rosters"][name]=={"parent_pairs":len(raw),"filtered_pairs":len(warm[name])},
             "exact parent warm-up cohort")
        sensor = observations["year2" if name=="year2" else "year1"]
        selected[name], disposition[name] = origins(warm[name],sensor,plan)
    fit_rows = [x[0] for x in selected["train"].values()]
    measured = [x[0]._replace(history=x[1]) for x in selected["train"].values()]
    solve = inputs[-1]
    models = {
        "base":{"memory":False,"exchange":False,**fit(fit_rows,False,False,solve)},
        "proxy":{"memory":True,"exchange":False,**fit(fit_rows,True,False,solve)},
        "radiant":{"memory":True,"exchange":False,**fit(measured,True,False,solve)},
    }
    scores = {}
    for year in ("year1","year2"):
        scores[year] = {}
        for lead in plan["horizons_hours"]:
            parent_issues, eligible = match_issues(warm[year],selected[year],lead,plan["utc_months"])
            old = baseline["scores"][year][str(lead)]
            need(old["pairs"]==len(parent_issues) and old["issue_sha256"]==sha256(encode(parent_issues)).hexdigest(),
                 "unchanged parent matched issues")
            scores[year][str(lead)] = evaluate(eligible,models,retention,lead,rooms) | {"parent_pairs":len(parent_issues)}
    deltas = {}
    for y in scores:
        deltas[y] = {}
        for room in rooms:
            r = scores[y]["1"]["rooms"][room]["all"]
            deltas[y][room] = {k:r["radiant_held"]["MAE_K"]-r[k]["MAE_K"] for k in ("base","proxy_held")}
    return {"study":plan["study"],"freeze_sha256":pin,"models":models,"origin_sensor_dispositions":disposition,
            "scores":scores,"primary":{"MAE_deltas_K":deltas,
                "criterion_met":all(d<0 for y in deltas.values() for r in y.values() for d in r.values())}}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action",choices=("freeze","capture","replay"))
    parser.add_argument("--freeze-sha256")
    args = parser.parse_args()
    plan = read(HERE/"protocol.json")
    bound = bind(plan)
    freeze = HERE/"freeze.json"
    manifest = {"study":plan["study"],"before_first_radiant_fit":True,
                "files_sha256":{name:digest(HERE/name) for name in FILES}}

    def keep(path, record):
        data = encode(record)
        if args.action=="replay":
            need(path.read_bytes()==data,f"exact replay {path.name}")
        else:
            with path.open("xb") as stream:
                stream.write(data)

    if args.action=="freeze":
        keep(freeze,manifest)
        print(digest(freeze))
        return
    pin = args.freeze_sha256
    need(pin==digest(freeze) and read(freeze)==manifest,"external pin and unchanged radiant study")
    out = HERE/"results"
    if args.action=="capture":
        out.mkdir()
    keep(out/"first-attempt.json",{"exclusive":True,"freeze_sha256":pin})
    result = analyze(plan,bound,pin)
    keep(out/"study.json",result)
    print(json.dumps({"status":"PASS","primary_met":result["primary"]["criterion_met"],
                      "study_sha256":digest(out/"study.json")}))


if __name__=="__main__":
    main()
