"""Pair issued room observations with measured radiant temperatures."""

from collections import Counter
from datetime import timedelta
from fractions import Fraction as Q
from hashlib import sha256
import json

HOUR = timedelta(hours=1)
MICRO = 10**6


def origins(rows, observations, plan):
    lo,hi = plan["radiant_screen_degC"]
    offset = plan["origin_radiant_label_before_issue_hours"]*HOUR
    chosen = {}
    counts = Counter()
    for row in rows:
        value = observations.get(row.issue-offset)
        if value is None:
            counts["no_source_label"] += 1
        elif None in value:
            counts["missing_reading"] += 1
        elif any(x < lo or x > hi for x in value):
            counts["outside_screen"] += 1
        else:
            counts["admitted"] += 1
            chosen[row.issue] = row,tuple(round(x*MICRO) for x in value)
    return chosen,counts


def match_issues(rows, selected, lead, months):
    tape = {row.issue:row for row in rows}
    issues, eligible = [], []
    for stamp in tape:
        if stamp.month not in months or any(stamp+i*HOUR not in tape for i in range(lead)):
            continue
        issues.append(stamp.isoformat())
        if stamp in selected:
            start,sensor = selected[stamp]
            eligible.append((start,sensor,tape[stamp+(lead-1)*HOUR].target))
    return issues,eligible


def metrics(errors):
    n = len(errors)
    if not n:
        return {"MAE_K":None,"bias_K":None,"p95_K":None}
    ordered = sorted(map(abs,errors))
    return {"MAE_K":Q(sum(ordered),n*MICRO),"bias_K":Q(sum(errors),n*MICRO),
            "p95_K":Q(ordered[(95*n+99)//100-1],MICRO)}


def evaluate(eligible, models, retention, lead, rooms):
    from memory import encode_weights, forecast

    names = ("persistence","base","proxy_dynamic","proxy_held","radiant_held")
    saved = [{tag:[] for tag in names} for _ in rooms]
    weights = {tag:encode_weights(card["coefficients"]) for tag,card in models.items()}
    large_gap = [[] for _ in rooms]
    for i,(row,sensor,target) in enumerate(eligible):
        predictions = {
            "persistence":row.start,
            "base":forecast(row,models["base"],retention,lead,weights["base"]),
            "proxy_dynamic":forecast(row,models["proxy"],retention,lead,weights["proxy"]),
            "proxy_held":forecast(row,models["proxy"],Q(1),lead,weights["proxy"]),
            "radiant_held":forecast(row._replace(history=sensor),models["radiant"],Q(1),lead,weights["radiant"]),
        }
        for j in range(len(rooms)):
            for name,value in predictions.items():
                saved[j][name].append(value[j]-target[j])
            if abs(row.start[j]-sensor[j]) >= MICRO//2:
                large_gap[j].append(i)
    dates = [x.issue.isoformat() for x,_,_ in eligible]
    raw = (json.dumps(dates,separators=(",",":"))+"\n").encode()
    return {"pairs":len(dates),"issue_sha256":sha256(raw).hexdigest(),
            "rooms":{room:{label:{"pairs":len(indices),**{
                   name:metrics([saved[j][name][i] for i in indices]) for name in names}}
                   for label,indices in (("all",range(len(dates))),("gap_ge_0_5_K",large_gap[j]))}
                   for j,room in enumerate(rooms)}}
