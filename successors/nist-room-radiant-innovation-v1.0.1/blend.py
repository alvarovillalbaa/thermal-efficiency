"""Exact continuous blending of the two retained issue-level air forecasts.

This exploratory comparison is pinned after the fixed-card results. It
does not choose operating strengths from the test outcomes.
"""

import argparse
from collections import Counter
from fractions import Fraction as Q
from itertools import product
import json
from pathlib import Path

from reuse import corrected, cards, UNIT
from run_reuse import HERE, Evaluation, admit, digest, encode, need, read, verify


PIN = "4f3cdaded62f1df866f1f11b4ae33e255b123357c3a4320e8110ecd558463222"
SELECTION = "d4743e517bc75f810b2f01e95ddb00c4d96258f8c7a9690ea0cc237c1142f6b1"
STUDY = "bafd0b3081ba765ffff28a6de6b13e5dbe1e0676eca50743ee771db3893d40ec"


def merge(intervals):
    result = []
    for a,b in sorted(intervals):
        if result and a<=result[-1][1]:
            result[-1] = (result[-1][0],max(b,result[-1][1]))
        else:
            result.append((a,b))
    return result


def mean_region(errors,capacity):
    corners = Counter()
    value = sum(abs(a) for a,_ in errors)
    slope = 0
    for a,d in errors:
        slope += d if a>0 else -d if a<0 else abs(d)
        if d:
            root = Q(-a,d)
            if 0<root<1:
                corners[root]+=2*abs(d)
    result = []
    left = Q(0)
    corners.setdefault(Q(1),0)
    for right,jump in sorted(corners.items()):
        end = value+slope*(right-left)
        if max(value,end)<=capacity:
            result.append((left,right))
        elif min(value,end)<=capacity:
            here = left+(capacity-value)/slope
            result.append((left,here) if value<=capacity else (here,right))
        left,value,slope = right,end,slope+jump
    return merge(result)


def rank_region(errors,limit,needed):
    starts,ends = Counter(),Counter()
    for a,d in errors:
        if not d:
            if abs(a)<=limit:
                starts[Q(0)]+=1
                ends[Q(1)]+=1
            continue
        roots = sorted((Q(-limit-a,d),Q(limit-a,d)))
        lo,hi = max(Q(0),roots[0]),min(Q(1),roots[1])
        if lo<=hi:
            starts[lo]+=1
            ends[hi]+=1
    points = sorted(starts.keys()|ends.keys()|{Q(0),Q(1)})
    result = []
    active = 0
    for i,p in enumerate(points):
        at = active+starts[p]
        if at>=needed:
            result.append((p,p))
        active = at-ends[p]
        if i+1<len(points) and active>=needed:
            result.append((p,points[i+1]))
    return merge(result)


def joined(a,b):
    return merge([(lo,hi) for x,y in product(a,b) if (lo:=max(x[0],y[0]))<=(hi:=min(x[1],y[1]))])


def tapes(reference, card, limits, forecast):
    rooms = [[],[]]
    for stamp,asked,state,cache,raw in reference:
        base = raw[int(asked)]
        candidate = base
        if not asked and any(x is not None for x in cache):
            current,air = state
            predicted = tuple(corrected(p,t,old,card,limits) for p,t,old in zip(current,air,cache,strict=True))
            candidate = forecast(stamp,predicted)
        for i,(a,b) in enumerate(zip(base,candidate,strict=True)):
            rooms[i].append((a,b-a))
    return rooms


def compare(plan,pin):
    verify(plan,PIN)
    need(digest(HERE/"results/calibration.json")==SELECTION and digest(HERE/"results/study.json")==STUDY,
         "same selected innovation forecast")
    decision = read(HERE/"results/calibration.json")["selected"]
    card = next(row for row in cards(plan) if row[0]==decision)
    need(decision!="driver","distinct forecasts for this contrast")
    evaluator = Evaluation(plan,admit(plan))
    table = []
    mean_only = rank_only = [(Q(0),Q(1))]
    for year in ("year1","year2"):
        hourly,episodes,forecast = evaluator.episode(year)
        for phase,run in episodes.items():
            pairs = tapes(run["trigger"][0],card,evaluator.limits,forecast)
            for room,errors in zip(evaluator.rooms,pairs,strict=True):
                n = len(errors)
                mean_limit = (hourly[room]["MAE_K"]+evaluator.margins["MAE_K"])*n*UNIT
                tail_limit = (hourly[room]["p95_K"]+evaluator.margins["p95_K"])*UNIT
                count = (95*n+99)//100
                mean = mean_region(errors,mean_limit)
                rank = rank_region(errors,tail_limit,count)
                mean_only,rank_only = joined(mean_only,mean),joined(rank_only,rank)
                table.append({"year":year,"phase":phase,"room":room,"issues":n,
                              "MAE_eligible_weights":mean,"p95_eligible_weights":rank})
    report = {"study":plan["study"],"stage":"exploratory exact prediction blend",
              "method_sha256":pin,"base_study_sha256":STUDY,"selected":decision,
              "panels":table,"MAE_common_weights":mean_only,"p95_common_weights":rank_only,
              "joint_common_weights":joined(mean_only,rank_only)}
    return report


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action",choices=("capture","replay"))
    parser.add_argument("--method-sha256",required=True)
    args = parser.parse_args()
    need(digest(Path(__file__))==args.method_sha256,"unchanged exploratory blend method")
    path = HERE/"results/blend.json"
    body = encode(compare(read(HERE/"protocol.json"),args.method_sha256))
    if args.action=="capture":
        with path.open("xb") as f:
            f.write(body)
    else:
        need(path.read_bytes()==body,"byte-identical blend replay")
    print(json.dumps({"status":"PASS","study_sha256":digest(path)}))
