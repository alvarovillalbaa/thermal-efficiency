"""Capture and replay empirical per-month budgets on the frozen forecast scores."""

from collections import defaultdict
from fractions import Fraction as Q
from pathlib import Path
import sys


HERE=Path(__file__).resolve().parent
CALENDAR=HERE.with_name("nist-room-calendar-frontier-v1")
OUT=HERE/"results"
FREEZE=HERE/"freeze.json"
METHOD=("README.md","protocol.json","run_guard.py","audit_guard.py","tests/test_guard.py")

sys.path.insert(0,str(CALENDAR))
import run_frontier as previous
from run_frontier import ARMS,claim,cli,digest,encode,load,parent,require,roles
from frontier import measure,select


def bind():
    plan=load(HERE/"protocol.json")
    _,bound,frozen,prior_freeze=previous.bind()
    mark=previous.admission(prior_freeze,plan["parent_freeze_sha256"])
    archived=previous.recorded(mark,plan["parent_study_sha256"])
    audit=CALENDAR/"results/audit.json"
    require(digest(audit)==plan["parent_audit_sha256"] and load(audit)["status"]=="PASS" and
            load(audit)["study_sha256"]==plan["parent_study_sha256"] and
            Q(plan["per_month_error_budget"])==Q(bound[0]["daily_error_budget"]),
            "same calendar evidence and error-budget fraction")
    method={"study":plan["study"],"parent_study_sha256":plan["parent_study_sha256"],
            "parent_audit_sha256":plan["parent_audit_sha256"],"files_sha256":{n:digest(HERE/n) for n in METHOD}}
    return plan,bound,frozen,archived,method


def blocks(rows):
    out=defaultdict(list)
    for row in rows:
        out[row[0][5:7]].append(row)
    return out


def caps(series,fraction):
    days=len({r[0] for r in series})
    return days,(days*fraction).__floor__()


def summarize(period):
    return {k:sum(row[k] for row in period) for k in
            ("declarations","correct_inside","false_inside","days_with_declarations","days_with_false_declarations")}


def optimize(plan,first,second,pooled):
    fraction=Q(plan["per_month_error_budget"])
    left,right=map(blocks,(first,second))
    require(set(left)==set(right),"same supported months")
    choices={}
    for part in sorted(left):
        n1,k1=caps(left[part],fraction)
        n2,k2=caps(right[part],fraction)
        trained=select(left[part],"month_room",n1,k1)
        oracle=select(right[part],"month_room",n2,k2)
        chosen=trained["thresholds_K"]
        retained=measure(right[part],chosen,"month_room")
        choices[part]={"year1_fit_days":n1,"year1_fit_budget":k1,"year1_cutoffs_K":chosen,
                       "year1_fit_counts":measure(left[part],chosen,"month_room"),"year2_days":n2,"year2_budget":k2,
                       "year2_guarded_transfer":retained,"year2_prior_pooled_transfer":measure(right[part],pooled,"month_room"),
                       "year2_diagnostic_counts":measure(right[part],oracle["thresholds_K"],"month_room"),
                       "year2_diagnostic_cutoffs_K":oracle["thresholds_K"]}
    return choices


def compute(plan,bound,original,archived,extracted,marker):
    _,groups,coefficients,_,_=extracted
    peak=previous.frozen_peak(original)
    threshold=Q(bound[0]["excursion_K"])
    training=parent.score_rows(groups["calibration"],coefficients,peak)
    test=parent.score_rows(groups["matched_transfer"],coefficients,peak)
    benchmark=archived["previous_matched_year2"]["endpoint"]["correct_inside"]
    cols={}
    names=("year2_guarded_transfer","year2_prior_pooled_transfer","year2_diagnostic_counts")
    for arm in ARMS:
        prior_arm=archived["scores"][arm]["month_room"]
        pooled={k:None if v is None else Q(v) for k,v in prior_arm["year1_selection"]["thresholds_K"].items()}
        choices=optimize(plan,roles(training,arm,threshold),roles(test,arm,threshold),pooled)
        summary={n:summarize([row[n] for row in choices.values()]) for n in names}
        risks={n:all(row[n]["days_with_false_declarations"]<=row["year2_budget"] for row in choices.values())
               for n in names}
        require(sum(row["year1_fit_budget"] for row in choices.values())<=archived["calendar"]["calibration_budget"]
                and summary["year2_prior_pooled_transfer"]==prior_arm["matched_year2_transfer"],
                "same pooled parent policy and disjoint fitting limits")
        cols[arm]={"by_month":choices,"year2_totals":summary,"every_month_within_budget":risks,
                   "correct_coverage_gain_under_all_month_budgets":risks["year2_guarded_transfer"] and
                   summary["year2_guarded_transfer"]["correct_inside"]>benchmark}
    return {"status":"PASS",**marker,"scores":cols,"endpoint_correct_benchmark":benchmark}


def admission(freeze,pin):
    require(digest(FREEZE)==pin and load(FREEZE)==freeze,"externally pinned monthly guard")
    return {"study":freeze["study"],"freeze_sha256":pin,"exclusive_first_capture":True}


def recorded(marker,pin):
    result=OUT/"study.json"
    require(digest(result)==pin and load(OUT/"first-attempt.json")==marker,"externally pinned monthly guard outcome")
    return load(result)


if __name__=="__main__":
    args=cli(actions=True)
    plan,bound,frozen,archived,method=bind()
    if args.action=="seal":
        require(not OUT.exists(),"fresh monthly error-budget study")
        claim(FREEZE,method)
        print(digest(FREEZE))
    else:
        marker=admission(method,args.freeze_sha256)
        if args.action=="capture":
            OUT.mkdir()
            claim(OUT/"first-attempt.json",marker)
            claim(OUT/"study.json",compute(plan,bound,frozen,archived,parent.extract(bound),marker))
        else:
            result=recorded(marker,args.study_sha256)
            require(encode(result)==encode(compute(plan,bound,frozen,archived,parent.extract(bound),marker)),
                    "byte-identical monthly-budget replay")
        print(digest(OUT/"study.json"))
