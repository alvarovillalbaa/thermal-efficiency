"""Independently verify passive certificates and integer state forecasts."""

from datetime import timedelta
from fractions import Fraction as Q
from hashlib import sha256
from itertools import groupby
import json
from math import ceil, lcm

from study import HERE, bind, encode, load, require, source

SCALE = 10**6
HOUR = timedelta(hours=1)
LAYOUTS = {"base": (False, False), "exchange": (False, True), "memory": (True, False), "memory_exchange": (True, True)}


def nearest(a, b):
    floor, residue = divmod(a, b)
    return floor + (residue * 2 > b or residue * 2 == b and floor % 2 != 0)


def interpolate(rows, retention, warmup):
    p, q = retention.numerator, retention.denominator
    for _, contiguous in groupby(enumerate(rows), key=lambda item: item[1].issue - item[0] * HOUR):
        old = None
        for index, (_, row) in enumerate(contiguous):
            incoming = tuple(nearest(v.numerator * SCALE, v.denominator) for v in (*row.start, *row.drivers, *row.target))
            temp, drivers, target = incoming[:2], incoming[2:5], incoming[5:]
            if old is None:
                slow = temp
            else:
                slow = tuple(nearest(p * s + (q-p) * t, q) for s, t in zip(slow, old))
            old = temp
            if index >= warmup:
                yield row.issue, temp, drivers, target, slow


def compile_model(saved, mode):
    use_memory, exchange = mode
    require((saved["memory"], saved["exchange"]) == mode, "correct model columns")
    parameters = tuple(map(Q, saved["coefficients"]))
    width = 5 if use_memory else 4
    require(len(parameters) == 2 * width + exchange, "exact parameter cardinality")
    denominator = lcm(*(v.denominator for v in parameters))
    integer = tuple(int(x * denominator) for x in parameters)
    return width, denominator, integer, parameters, exchange


def columns(temp, drivers, slow, i, width):
    outside, power, duct = drivers
    local = [SCALE, outside-temp[i], power, duct]
    if width == 5:
        local.append(slow[i]-temp[i])
    return local


def prediction(row, card, retention, times):
    width, denominator, coeff, _, exchange = card
    _, t, drivers, _, bulk = row
    p, q = retention.numerator, retention.denominator
    for _ in range(times):
        out = []
        for j in range(2):
            axes = columns(t, drivers, bulk, j, width)
            value = sum(coeff[j*width+i]*x for i,x in enumerate(axes))
            value += coeff[-1] * (t[1-j]-t[j]) if exchange else 0
            out.append(t[j] + nearest(value, denominator))
        bulk = tuple(nearest(p * v + (q-p) * t[j], q) for j,v in enumerate(bulk))
        t = tuple(out)
    return t


def certificate(rows, saved, kit):
    width, denominator, coeff, parameters, exchange = kit
    grad = [0] * len(parameters)
    for _, temp, drivers, target, bulk in rows:
        for room in range(2):
            axes = columns(temp, drivers, bulk, room, width)
            local = [(i + room * width, x) for i,x in enumerate(axes)]
            if exchange:
                local.append((len(parameters)-1, temp[1-room]-temp[room]))
            residual = sum(coeff[i]*x for i,x in local) - denominator*(target[room]-temp[room])
            for i,x in local:
                grad[i] += residual*x
    multipliers = {name: Q(v) for name,v in saved["active_multipliers"].items()}
    for room in range(2):
        weights = [room*width+1] + ([room*width+4] if width == 5 else [])
        for i in weights:
            multiplier = multipliers.pop(f"nonnegative_{i}", Q(0))
            require(parameters[i] >= 0 and multiplier >= 0 and not parameters[i]*multiplier, "nonnegative heat weight")
            grad[i] -= multiplier * denominator
        if exchange:
            weights.append(len(parameters)-1)
        total = sum(parameters[i] for i in weights)
        multiplier = multipliers.pop(f"unit_sum_{room}", Q(0))
        require(total <= 1 and multiplier >= 0 and (total == 1 or multiplier == 0), "nonnegative current-room weight")
        for i in weights:
            grad[i] += multiplier * denominator
    if exchange:
        multiplier = multipliers.pop("reciprocal_nonnegative", Q(0))
        require(parameters[-1] >= 0 and multiplier >= 0 and not parameters[-1]*multiplier, "passive reciprocal exchange")
        grad[-1] -= multiplier*denominator
    require(not multipliers and not any(grad), "exact active-face least-squares optimum")


def main():
    plan = load(HERE / "protocol.json")
    result = load(HERE / "results/study.json")
    rooms, raw = source(bind(plan))
    values = []
    require([x["retention"] for x in result["selection"]] == plan["retention_candidates"], "complete frozen selection")
    for record in result["selection"]:
        r = Q(record["retention"])
        data = list(interpolate(raw["train"], r, plan["history_hours"]))
        cut = int(len(data) * Q(plan["development_fraction"]))
        saved = record["model"]
        kit = compile_model(saved, LAYOUTS["memory"])
        certificate(data[:cut-1], saved, kit)
        forecasts = [prediction(row, kit, r, 1) for row in data[cut:]]
        errors = sum(abs(x-y) for pair,row in zip(forecasts,data[cut:],strict=True) for x,y in zip(pair,row[3],strict=True))
        mae = Q(errors, len(forecasts)*2*SCALE)
        require(mae == Q(record["pooled_MAE_K"]) and record["calibration_pairs"] == cut-1 and
                record["validation_pairs"] == len(forecasts), "independent chronological selection scores")
        values.append(mae)
    selection = plan["retention_candidates"][values.index(min(values))]
    require(selection == result["selected_retention"], "same earliest minimum")
    r = Q(selection)
    retained = {name: list(interpolate(rows, r, plan["history_hours"])) for name,rows in raw.items()}
    for name, rows in retained.items():
        require(result["warm_rosters"][name] == {"parent_pairs":len(raw[name]),"filtered_pairs":len(rows)}, "exact warm-up cohorts")
    kits = {tag: compile_model(result["models"][tag], kind) for tag,kind in LAYOUTS.items()}
    for tag, kit in kits.items():
        certificate(retained["train"], result["models"][tag], kit)
    predictions = scores = 0
    contrast = {}
    for year in ("year1", "year2"):
        contrast[year] = {}
        blocks = {row[0]: row for row in retained[year]}
        for h in plan["evaluation_horizons_hours"]:
            saved = result["scores"][year][str(h)]
            terms = [(time, row, blocks[time+(h-1)*HOUR][3]) for time,row in blocks.items() if time.month in plan["utc_months"]
                     and all(time + beat*HOUR in blocks for beat in range(h))]
            require(len(terms) == saved["pairs"] and sha256(encode([k.isoformat() for k,_,_ in terms])).hexdigest() == saved["issue_sha256"],
                    "exact matched one- and six-hour targets")
            for arm, kit in {**kits,"persistence":None}.items():
                errors = [tuple(x-y for x,y in zip(prediction(row,kit,r,h) if kit is not None else row[1],target,strict=True))
                          for _,row,target in terms]
                for i,room in enumerate(rooms):
                    series = [pair[i] for pair in errors]
                    sorted_error = sorted(map(abs,series))
                    stat = {"MAE_K":Q(sum(sorted_error),len(series)*SCALE),"bias_K":Q(sum(series),len(series)*SCALE),
                            "p95_K":Q(sorted_error[ceil(Q(95*len(series),100))-1],SCALE)}
                    require(stat == {k:Q(v) for k,v in saved["rooms"][room][arm].items()}, "exact independent forecast metrics")
                    scores += 1
                predictions += 2*len(errors)
            if h == 1:
                contrast[year] = {room: str(Q(rows["memory"]["MAE_K"])-Q(rows["base"]["MAE_K"])) for room,rows in saved["rooms"].items()}
    require(result["primary"] == {"deltas_MAE_K":contrast,"criterion_met":all(Q(x)<0 for a in contrast.values() for x in a.values())},
            "primary conclusion matches fixed comparisons")
    print(json.dumps({"status":"PASS","exact_fit_certificates":len(kits)+len(values), "prediction_errors":predictions,"score_blocks":scores}))


if __name__ == "__main__":
    main()
