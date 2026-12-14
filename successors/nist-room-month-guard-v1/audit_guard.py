"""Verify literal month-level calibration, diagnostics and fixed transfer."""

from collections import Counter
from fractions import Fraction as Q
import sys

from run_guard import ARMS,admission,bind,cli,encode,parent,recorded,require
from audit_frontier import evaluate,independent_family
from audit_peak import canonical_scores,literal_table


def audit(plan,bound,original,archived,extracted,result):
    _,parts,coefficients,files,columns=extracted
    fits={room:tuple(map(Q,card["coefficients"])) for room,card in original["fit"].items()}
    raw={year:{kind:literal_table(paths[kind],cols) for kind,cols in columns.items()}
         for year,paths in files.items()}
    roles1,roles2=(canonical_scores(raw[year],parts[part],bound[0]["horizon_hours"],coefficients,fits)
                    for year,part in (("year1","calibration"),("year2","matched_transfer")))
    limit=Q(bound[0]["excursion_K"])
    fraction=Q(plan["per_month_error_budget"])
    count=Counter()
    names=("year2_guarded_transfer","year2_prior_pooled_transfer","year2_diagnostic_counts")
    benchmark=archived["previous_matched_year2"]["endpoint"]["correct_inside"]
    require(benchmark==result["endpoint_correct_benchmark"],"same prior endpoint comparison")
    for index,arm in enumerate(ARMS):
        selected=result["scores"][arm]
        def rows(table,month):
            return [(date,room,scores[index],peak>limit) for date,entries in table.items() if date[5:7]==month
                    for room,peak,scores,_ in entries]
        months={date[5:7] for date in roles1}
        require(months=={date[5:7] for date in roles2}==set(selected["by_month"]),"same target month partition")
        previous=archived["scores"][arm]["month_room"]["year1_selection"]["thresholds_K"]
        totals={name:Counter() for name in names}
        passed=dict.fromkeys(names,True)
        for month,record in selected["by_month"].items():
            cal,run=rows(roles1,month),rows(roles2,month)
            n1,n2=(len({d for d,_,_,_ in p}) for p in (cal,run))
            k1,k2=(int(n*fraction) for n in (n1,n2))
            require((record["year1_fit_days"],record["year1_fit_budget"],record["year2_days"],record["year2_budget"])==
                    (n1,k1,n2,k2),"actual complete day denominator in each calendar month")
            trained=independent_family(cal,"month_room",n1,k1)["thresholds_K"]
            retrospective=independent_family(run,"month_room",n2,k2)["thresholds_K"]
            require(encode(trained)==encode(record["year1_cutoffs_K"]) and
                    encode(retrospective)==encode(record["year2_diagnostic_cutoffs_K"]) and
                    evaluate(cal,"month_room",trained,True)==record["year1_fit_counts"],
                    "independent local optima, calibration-only transfer inputs")
            for name,cutoffs in zip(names,(trained,previous,retrospective),strict=True):
                outcome=evaluate(run,"month_room",cutoffs,True)
                require(record[name]==outcome,"independent unchanged month threshold application")
                totals[name].update(outcome)
                passed[name] &= outcome["days_with_false_declarations"]<=k2
            count["score_month_comparisons_checked"]+=1
            count["local_optima_checked"]+=2
        require(selected["year2_totals"]==totals and selected["every_month_within_budget"]==passed and
                selected["correct_coverage_gain_under_all_month_budgets"]==(
                    passed[names[0]] and totals[names[0]]["correct_inside"]>benchmark),
                "reconstructed monthly guard and whole-period comparison")
    return {"status":"PASS",**count,
            "literal_room_hours":sum(map(len,roles1.values()))+sum(map(len,roles2.values()))}


if __name__=="__main__":
    args=cli()
    plan,bound,frozen,archived,method=bind()
    marker=admission(method,args.freeze_sha256)
    result=recorded(marker,args.study_sha256)
    require(result["status"]=="PASS" and all(result[k]==v for k,v in marker.items()),"same first monthly-budget outcome")
    sys.stdout.buffer.write(encode(audit(plan,bound,frozen,archived,parent.extract(bound),result)|
                                   {"study_sha256":args.study_sha256}))
