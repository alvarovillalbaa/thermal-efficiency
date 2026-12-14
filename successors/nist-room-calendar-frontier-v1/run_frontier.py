"""Replay exact calendar-conditioned threshold choices on frozen NIST scores."""

from fractions import Fraction as Q
from pathlib import Path
import sys

from frontier import measure,select


HERE=Path(__file__).resolve().parent
OWNER=HERE.parents[1]
PEAK=HERE.with_name("nist-room-peak-forecast-v1")
RECEIPT=OWNER/"docs/results/2026/11-28/nist-room-peak-forecast-verification.json"
FREEZE=HERE/"freeze.json"
OUT=HERE/"results"
METHOD=("README.md","protocol.json","frontier.py","run_frontier.py","audit_frontier.py","tests/test_frontier.py")

sys.path.insert(0,str(PEAK))
import run_peak as parent
from run_peak import ARMS,claim,cli,digest,encode,load,require


def bind():
    plan=load(HERE/"protocol.json")
    require(digest(RECEIPT)==plan["peak_receipt_sha256"],"pinned frozen peak result")
    receipt=load(RECEIPT)
    require(receipt["status"]=="PASS" and
            all(digest(OWNER/path)==pin for path,pin in receipt["files_sha256"].items()),
            "same audited forecasts, fitted scores and data")
    bound,method=parent.bind()
    marker=parent.admit(method,digest(PEAK/"freeze.json"))
    original=parent.recorded(marker,receipt["files_sha256"][
        f'{PEAK.relative_to(OWNER).as_posix()}/results/study.json'])
    require([original["scores"][key]["endpoint"]["days"] for key in plan["cohorts"]]==[143,132],
            "same complete calibration and matched transfer rosters")
    freeze={"study":plan["study"],"peak_receipt_sha256":plan["peak_receipt_sha256"],
            "files_sha256":{f:digest(HERE/f) for f in METHOD}}
    return plan,bound,original,freeze


def roles(dates,arm,limit):
    return [(date,room,scores[arm],actual>limit)
            for date,rows in dates.items() for room,actual,scores,_ in rows]


def frozen_peak(original):
    return {room:tuple(map(Q,row["coefficients"])) for room,row in original["fit"].items()}


def prior_totals(row):
    return {"declarations":row["declarations"],"correct_inside":row["declarations"]-row["false_declarations"],
            "false_inside":row["false_declarations"],"days_with_declarations":row["days_with_declarations"],
            "days_with_false_declarations":row["days_with_false_declarations"]}


def compute(plan,parent_inputs,original,source,marker):
    _,groups,coefficients,_,_=source
    peak=frozen_peak(original)
    limit=Q(parent_inputs[0]["excursion_K"])
    budget=Q(parent_inputs[0]["daily_error_budget"])
    calibration,transfer=(groups[label] for label in plan["cohorts"])
    require(set(d[5:7] for d in calibration)==set(d[5:7] for d in transfer),
            "only matched observable target months")
    calibrate=parent.score_rows(calibration,coefficients,peak)
    evaluate=parent.score_rows(transfer,coefficients,peak)
    n1,n2=len(calibrate),len(evaluate)
    k1=max(0,((n1+1)*budget).__floor__()-1)
    k2=(n2*budget).__floor__()
    baseline={arm:prior_totals(original["scores"]["matched_transfer"][arm]) for arm in ARMS}
    cases={}
    for arm in ARMS:
        require(original["thresholds"][arm]["rank"]-1==k1,"same strict rank budget")
        tables = {}
        cal=roles(calibrate,arm,limit)
        matched=roles(evaluate,arm,limit)
        for family in plan["families"]:
            selection=select(cal,family,n1,k1)
            chosen=selection["thresholds_K"]
            retained=measure(matched,chosen,family)
            diagnostic=select(matched,family,n2,k2)
            from_same_year=measure(matched,diagnostic["thresholds_K"],family)
            better=(retained["correct_inside"]>baseline["endpoint"]["correct_inside"] and
                    retained["days_with_false_declarations"]<=k2)
            tables[family]={"year1_selection":selection,"matched_year2_transfer":retained,
                            "year2_diagnostic_selection":diagnostic,"year2_diagnostic_scores":from_same_year,
                            "improves_correct_inside_under_daily_budget":better}
        cases[arm]=tables
    return {"status":"PASS",**marker,"calendar":{"calibration_days":n1,"matched_year2_days":n2,
            "calibration_budget":k1,"matched_year2_budget":k2},"previous_matched_year2":baseline,"scores":cases}


def admission(freeze,pin):
    require(digest(FREEZE)==pin and load(FREEZE)==freeze,"externally pinned calendar frontier")
    return {"study":freeze["study"],"freeze_sha256":pin,"exclusive_first_capture":True}


def recorded(marker,pin):
    path=OUT/"study.json"
    require(digest(path)==pin and load(OUT/"first-attempt.json")==marker,"externally pinned calendar frontier outcome")
    return load(path)


if __name__=="__main__":
    opts=cli(actions=True)
    plan,bound,original,freeze=bind()
    if opts.action=="seal":
        require(not OUT.exists(),"fresh calendar policy study")
        claim(FREEZE,freeze)
        print(digest(FREEZE))
    else:
        marker=admission(freeze,opts.freeze_sha256)
        if opts.action=="capture":
            OUT.mkdir()
            claim(OUT/"first-attempt.json",marker)
            claim(OUT/"study.json",compute(plan,bound,original,parent.extract(bound),marker))
        else:
            result=recorded(marker,opts.study_sha256)
            require(encode(result)==encode(compute(plan,bound,original,parent.extract(bound),marker)),
                    "byte-identical calendar policy replay")
        print(digest(OUT/"study.json"))
