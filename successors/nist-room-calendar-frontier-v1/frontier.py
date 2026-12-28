"""Exact score-prefix and date-union optimization."""

from itertools import groupby,product
from typing import NamedTuple


class Option(NamedTuple):
    good: int
    false: int
    mask: int
    cutoff: object


class Choice(NamedTuple):
    good: int
    false: int
    cost: int
    cutoffs: tuple


def threshold_key(x):
    return -1 if x is None else x


def rank(state):
    return -state.good,state.false,state.cost,tuple(threshold_key(x) for x in state.cutoffs)


def replace_if_better(table,key,value):
    if key not in table or rank(value)<rank(table[key]):
        table[key]=value


def compress(rows,day_bits):
    """All score prefixes, retaining one representative per false-day set."""
    kept={0:Option(0,0,0,None)}
    good=false=mask=0
    for cutoff,items in groupby(sorted(rows,key=lambda row:row[2]),key=lambda row:row[2]):
        for date,_,_,bad in items:
            if bad:
                false += 1
                mask |= day_bits[date]
            else:
                good += 1
        new=Option(good,false,mask,cutoff)
        incumbent=kept.get(mask)
        if incumbent is None or (-good,false,threshold_key(cutoff)) < (
                -incumbent.good,incumbent.false,threshold_key(incumbent.cutoff)):
            kept[mask]=new
    return tuple(kept.values())


def key_for(date,room,family):
    if family=="global":
        return "*"
    month=date[5:7]
    return month if family=="month" else f"{month}:{room}"


def month_frontier(rows,family):
    dates=sorted({row[0] for row in rows})
    bits={d:1<<i for i,d in enumerate(dates)}
    groups={}
    for row in rows:
        groups.setdefault(key_for(row[0],row[1],family),[]).append(row)
    keys=sorted(groups)
    choices={}
    for options in product(*(compress(groups[k],bits) for k in keys)):
        risk=0
        for option in options:
            risk |= option.mask
        cost=risk.bit_count()
        replace_if_better(choices,cost,Choice(sum(o.good for o in options),sum(o.false for o in options),
                                             cost,tuple(o.cutoff for o in options)))
    return keys,choices


def select(rows,family,n,budget):
    groups={}
    for row in rows:
        day=row[0]
        key="*" if family=="global" else day[5:7]
        groups.setdefault(key,[]).append(row)
    labels=[]
    states={0:Choice(0,0,0,())}
    for key in sorted(groups):
        new_labels,local=month_frontier(groups[key],family)
        labels.extend(new_labels)
        next_states={}
        for old,new in product(states.values(),local.values()):
            risk=old.cost+new.cost
            replace_if_better(next_states,risk,Choice(old.good+new.good,old.false+new.false,risk,old.cutoffs+new.cutoffs))
        states=next_states
    optimum=states[0]
    frontier=[]
    chosen=None
    for k in range(n+1):
        if k in states and rank(states[k])<rank(optimum):
            optimum=states[k]
        frontier.append([optimum.good,optimum.false,optimum.cost])
        if k==budget:
            chosen=dict(zip(labels,optimum.cutoffs,strict=True))
    return {"thresholds_K":chosen,"fit_budget":budget,"frontier_by_day_allowance":frontier}


def measure(rows,thresholds,family):
    correct=wrong=0
    declared_days,wrong_days=set(),set()
    for date,room,score,bad in rows:
        key=key_for(date,room,family)
        cutoff=thresholds[key]
        if cutoff is not None and score<=cutoff:
            declared_days.add(date)
            if bad:
                wrong += 1
                wrong_days.add(date)
            else:
                correct += 1
    return {"declarations":correct+wrong,"correct_inside":correct,"false_inside":wrong,
            "days_with_declarations":len(declared_days),"days_with_false_declarations":len(wrong_days)}
