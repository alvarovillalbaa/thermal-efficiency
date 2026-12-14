"""Check the radiant join, exact fit certificates, and every forecast score."""

from collections import Counter
import csv
from datetime import datetime,timedelta,timezone
from decimal import Decimal
from fractions import Fraction as Q
from hashlib import sha256
import json
from math import ceil
import sys

from run_radiant import HERE, OWNER, PARENT, bind, digest, encode, need, read

HOUR = timedelta(hours=1)
MICRO = 10**6


def decode(plan,year):
    path = OWNER/plan["source_files"][year]["indoor"][0]
    with path.open(newline="",encoding="utf-8-sig") as stream:
        reader = csv.reader(stream)
        header = next(reader)
        look = [header.index(name) for name in plan["radiant_columns"]]
        ti = header.index("Timestamp")
        observations = {}
        for values in reader:
            at = datetime.fromisoformat(values[ti].replace(" ","T")).astimezone(timezone.utc)
            out = []
            for j in look:
                text = values[j].strip()
                value = Decimal(text) if text and text.lower()!="na" else None
                out.append(Q(value) if value is not None and value.is_finite() else None)
            need(at not in observations,"unique source clock")
            observations[at] = tuple(out)
    return observations


def audit_join(warm, data, plan, nearest):
    result, readbacks = {}, Counter()
    limits = plan["radiant_screen_degC"]
    offset = timedelta(hours=plan["origin_radiant_label_before_issue_hours"])
    for row in warm:
        time = row[0]
        key = time-offset
        if key not in data:
            readbacks["no_source_label"] += 1
            continue
        left,right = data[key]
        if left is None or right is None:
            readbacks["missing_reading"] += 1
            continue
        if min(left,right)<limits[0] or max(left,right)>limits[1]:
            readbacks["outside_screen"] += 1
            continue
        sensors = tuple(nearest(v.numerator*MICRO,v.denominator) for v in (left,right))
        result[time] = row,sensors
        readbacks["admitted"] += 1
    return result,readbacks


def score(errors):
    n = len(errors)
    magnitudes = sorted(abs(x) for x in errors)
    if n == 0:
        return dict.fromkeys(("MAE_K","bias_K","p95_K"))
    den = n*MICRO
    return {"MAE_K":Q(sum(magnitudes),den),"bias_K":Q(sum(errors),den),
            "p95_K":Q(magnitudes[ceil(Q(95*n,100))-1],MICRO)}


def main():
    plan = read(HERE/"protocol.json")
    result = read(HERE/"results/study.json")
    need(result["freeze_sha256"] == digest(HERE/"freeze.json"),"recorded radiant freeze")
    parent,bound,baseline = bind(plan)
    rooms,raw = parent.source(bound)
    sys.path.insert(0,str(PARENT))
    try:
        from audit import certificate, compile_model, interpolate, nearest, prediction
    finally:
        sys.path.pop(0)
    r = Q(plan["air_proxy_retention"])
    warm = {name:list(interpolate(rows,r,plan["history_hours"])) for name,rows in raw.items()}
    measurements = {year:decode(plan,year) for year in ("year1","year2")}
    picks = {}
    for name,rows in warm.items():
        data = measurements["year2" if name=="year2" else "year1"]
        picks[name],found = audit_join(rows,data,plan,nearest)
        need(result["origin_sensor_dispositions"][name] == found,"all admitted and screened origin observations")
    cards = result["models"]
    kits = {name:compile_model(cards[name],(name!="base",False)) for name in ("base","proxy","radiant")}
    for name,kit in kits.items():
        train = [(*row[:4],observed) if name=="radiant" else row for row,observed in picks["train"].values()]
        certificate(train,cards[name],kit)
    offsets = {"base":r,"proxy_dynamic":r,"proxy_held":Q(1),"radiant_held":Q(1)}
    arm_kits = {"base":"base","proxy_dynamic":"proxy","proxy_held":"proxy","radiant_held":"radiant"}
    comparisons = groups = 0
    deltas = {}
    for year in ("year1","year2"):
        available = {row[0]:row for row in warm[year]}
        deltas[year] = {}
        for lead in plan["horizons_hours"]:
            cases, prior = [], []
            for issue in available:
                tail = [available.get(issue+i*HOUR) for i in range(lead)]
                if issue.month in plan["utc_months"] and None not in tail:
                    prior.append(issue.isoformat())
                    if issue in picks[year]:
                        row,sensors = picks[year][issue]
                        cases.append((row,sensors,tail[-1][3]))
            saved = result["scores"][year][str(lead)]
            need(sha256(encode(prior)).hexdigest()==baseline["scores"][year][str(lead)]["issue_sha256"] and
                 len(prior)==saved["parent_pairs"] and len(cases)==saved["pairs"] and
                 sha256(encode([row[0].isoformat() for row,_,_ in cases])).hexdigest()==saved["issue_sha256"],
                 "exact parent and radiant-admitted forecast issues")
            observed_errors = {room:{g:{arm:[] for arm in plan["arms"]}
                               for g in ("all","gap_ge_0_5_K")} for room in rooms}
            for row,measure,target in cases:
                predicted = {"persistence":row[1]}
                for arm,model in arm_kits.items():
                    start = (*row[:4],measure) if model=="radiant" else row
                    predicted[arm] = prediction(start,kits[model],offsets[arm],lead)
                if lead==1:
                    need(predicted["proxy_held"]==predicted["proxy_dynamic"],"proxy dynamics enter after issue")
                for i,room in enumerate(rooms):
                    for arm,values in predicted.items():
                        e = values[i]-target[i]
                        observed_errors[room]["all"][arm].append(e)
                        if abs(row[1][i]-measure[i]) >= 500000:
                            observed_errors[room]["gap_ge_0_5_K"][arm].append(e)
                        comparisons += 1
            for room,buckets in observed_errors.items():
                for label,errors in buckets.items():
                    summary = {arm:score(values) for arm,values in errors.items()}
                    projected = {"pairs":len(errors["base"]),**summary}
                    need(json.loads(encode(projected))==saved["rooms"][room][label],"exact room scores in each subgroup")
                    groups += 1
                    if lead==1 and label=="all":
                        deltas[year][room] = {tag:summary["radiant_held"]["MAE_K"]-summary[tag]["MAE_K"]
                                               for tag in ("base","proxy_held")}
    met = all(x<0 for rooms in deltas.values() for row in rooms.values() for x in row.values())
    need(result["primary"]==json.loads(encode({"MAE_deltas_K":deltas,"criterion_met":met})),"exact primary comparison")
    print(json.dumps({"status":"PASS","fit_certificates":len(kits),"endpoint_errors":comparisons,"score_groups":groups}))


if __name__=="__main__":
    main()
