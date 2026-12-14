"""Causal caches and scoring for fixed radiant requests."""

from collections import defaultdict
from datetime import timedelta
from fractions import Fraction as Q
from itertools import chain, product


HOUR = timedelta(hours=1)
UNIT = 10**6
METRICS = ("MAE_K","p95_K")


def cards(plan):
    yield "driver",Q(0),None
    for retention,cap in product(plan["retentions_per_hour"],plan["maximum_applied_correction_K"]):
        yield f"retention:{retention}/cap:{cap or 'none'}",Q(retention),None if cap is None else Q(cap)*UNIT


def clamp(value, limits):
    lo, hi = limits
    return max(lo,min(hi,value))


def observations(calendar, requests, rows, state, sample, maximum_age):
    """Build planning features without reading an unrequested radiant sample."""
    last = [None,None]
    for issue in chain.from_iterable(calendar):
        asked = issue in requests
        drivers = state(issue)
        if asked and drivers is not None:
            proxy,air = drivers
            for room,value in enumerate(sample(issue)):
                if value is not None:
                    last[room] = issue,value-proxy[room],value-air[room]
        if issue not in rows:
            continue
        ages = tuple(None if old is None or not 0 < (issue-old[0])//HOUR <= maximum_age
                     else ((issue-old[0])//HOUR,*old[1:]) for old in last)
        yield issue,asked,drivers,ages,rows[issue]


def corrected(proxy,air,cached,card,limits):
    if cached is None:
        return proxy
    age,residual,gap = cached
    if card=="copied_gap":
        return clamp(air+gap,limits)
    _,retention,cap = card
    correction = retention**age*residual
    if cap is not None:
        correction = clamp(correction,(-cap,cap))
    return clamp(proxy+round(correction),limits)


def statistics(values):
    n = len(values)
    ordered = sorted(map(abs,values))
    return {"MAE_K":Q(sum(ordered),n*UNIT),"p95_K":Q(ordered[(95*n+99)//100-1],UNIT),
            "bias_K":Q(sum(values),n*UNIT)}


def scores(items, card, forecast, limits, rooms, by_age=False):
    ledger = [[] for _ in rooms]
    ages = [defaultdict(list) for _ in rooms]
    for issue,asked,state,cached,errors in items:
        if asked:
            used = errors[1]
        elif card[0]=="driver":
            used = errors[0]
        else:
            proxy,air = state
            sensors = tuple(corrected(p,a,z,card,limits) for p,a,z in zip(proxy,air,cached,strict=True))
            used = forecast(issue,sensors)
        for i,value in enumerate(used):
            ledger[i].append(value)
            if by_age and not asked:
                key = "no_cache" if cached[i] is None else str(cached[i][0])
                ages[i][key].append((abs(errors[0][i]),abs(value)))
    result = {"rooms":{room:statistics(ledger[i]) for i,room in enumerate(rooms)}}
    if by_age:
        result["skipped_age"] = {room:{age:{"issues":len(pairs),
            "mean_absolute_error_change_K":Q(sum(b-a for a,b in pairs),len(pairs)*UNIT)}
            for age,pairs in ages[i].items()} for i,room in enumerate(rooms)}
    return result


def penalties(cards,hourly):
    return {r:{k:v[k]-hourly[r][k] for k in METRICS} for r,v in cards["rooms"].items()}


def worst(arms):
    room_cards = [card for arm in arms for card in arm.values()]
    return {k:max(card[k] for card in room_cards) for k in METRICS}
