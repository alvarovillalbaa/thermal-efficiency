"""Audit the same frozen result by propagating grouped release bands forward."""

import argparse
from bisect import bisect_left
from collections import Counter
from itertools import groupby, product
from pathlib import Path
import sys
from unittest.mock import patch

STUDY = Path(__file__).resolve().parents[1] / "successors/nist-room-variable-feedback-v1.0.1"
sys.path.insert(0,str(STUDY))
from run_grouped_delay import FREEZE, OUT, bind, digest, encode, load, require
import audit_variable_delay as independent


def forward_states(rows,domains,cap,slots):
    hourly = [(hour,list(cases)) for hour,cases in groupby(rows,key=lambda r:r[0])]
    issues = [h for h,_ in hourly]
    start = (0,0,0)
    states = {(start,start,()):(0,0,0,0)}
    checked = 0
    for now,(_,group) in enumerate(hourly):
        merged = {}
        target_day = group[0][1]
        for (shared,daily,pending),score in states.items():
            groups = Counter(pending)
            choices = []
            for entry,n in sorted(groups.items()):
                earliest,latest,_,_,_ = entry
                require(now<=latest,"no report passes its latest observable issue")
                options = (0,) if now<earliest else (n,) if now==latest else range(n+1)
                choices.append((entry,n,options))
            for counts in product(*(limits for _,_,limits in choices)):
                ledgers = [None if state is None else list(state) for state in (shared,daily)]
                active = []
                for ((first,last,day,bad,mask),n,_),released in zip(choices,counts,strict=True):
                    if released and bad:
                        for k,ledger in enumerate(ledgers):
                            if ledger is not None and mask & (1 << k):
                                ledger[1] |= 1 << day
                                ledger[2] += released
                    active.extend([(max(now+1,first),last,day,bad,mask)]*(n-released))
                for k,ledger in enumerate(ledgers):
                    if ledger is not None and ledger[0]+ledger[1].bit_count()==cap:
                        ledgers[k] = None
                keep = []
                for first,last,day,bad,mask in active:
                    for k,ledger in enumerate(ledgers):
                        if not mask & (1 << k):
                            continue
                        if ledger is None:
                            mask &= ~(1 << k)
                        elif ledger[1] & (1 << day) and (k==1 or bad):
                            mask &= ~(1 << k)
                            if k==0:
                                ledger[2] += 1
                    if mask:
                        keep.append((first,last,day,bad,mask))
                for k,ledger in enumerate(ledgers):
                    if ledger is not None:
                        live = (1 << target_day)
                        for _,_,d,_,mask in keep:
                            if mask & (1 << k):
                                live |= 1 << d
                        ledger[0] += (ledger[1] & ~live).bit_count()
                        ledger[1] &= live
                correct = false = 0
                for issue,day,bad,base in group:
                    ask = 0
                    for k,ledger in enumerate(ledgers):
                        if ledger is None:
                            continue
                        past,confirmed,spent = ledger
                        committed = [d for _,_,d,_,mask in keep if mask & (1 << k)]
                        reserved = confirmed
                        for d in committed:
                            reserved |= 1 << d
                        require(spent+len(committed)<=cap*slots and past+reserved.bit_count()<=cap,
                                "state reservations always cover outstanding errors")
                        reserved |= 1 << day
                        units = committed.count(day) if k else spent+len(committed)
                        if not confirmed & (1 << day) and past+reserved.bit_count()<=cap and units<(slots if k else cap*slots):
                            ask |= 1 << k
                    if ask:
                        band = independent.delay_range(domains,bad)
                        first = bisect_left(issues,base+band.start)
                        last = bisect_left(issues,base+band.stop-1)
                        require(issue<base and first>now,"uncertain reports cannot settle at the same issue")
                        keep.append((first,last,day,bad,ask))
                    delta = int(bool(ask & 2))-int(bool(ask & 1))
                    correct += delta*(not bad)
                    false += delta*bad
                key = (*(None if x is None else tuple(x) for x in ledgers),tuple(sorted(keep)))
                bounds = (score[0]+correct,score[1]+correct,score[2]+false,score[3]+false)
                old = merged.setdefault(key,bounds)
                merged[key] = (min(old[0],bounds[0]),max(old[1],bounds[1]),min(old[2],bounds[2]),max(old[3],bounds[3]))
        checked += len(states)
        states = merged
    a,b,c,d = zip(*states.values(),strict=True)
    return dict(zip(independent.EXTREMA,(min(a),max(b),min(c),max(d)),strict=True)),checked


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action", choices=("audit",))
    cli.add_argument("--freeze-sha256",required=True)
    cli.add_argument("--study-sha256",required=True)
    args = cli.parse_args()
    plan,caps,hour,context,prior,method = bind()
    result = OUT / "study.json"
    marker = {"study":plan["study"],"freeze_sha256":args.freeze_sha256}
    require(digest(FREEZE)==args.freeze_sha256 and load(FREEZE)==method,"pinned grouped-clock method")
    require(digest(result)==args.study_sha256 and load(OUT / "first-attempt.json")==marker,"pinned grouped-clock result")
    with patch.object(independent,"acceptance",forward_states):
        evidence = independent.audit(plan,caps,hour,context,prior,load(result),marker)
    sys.stdout.buffer.write(encode(evidence | marker | {"study_sha256":args.study_sha256,"audit_method":"forward release-band multisets"}))


if __name__=="__main__":
    main()
