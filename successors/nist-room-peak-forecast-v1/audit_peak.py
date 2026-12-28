"""Check the fit and all decisions using literal measurement timestamps."""

from bisect import bisect_left
from fractions import Fraction as Q
from itertools import permutations, product
from math import prod
from statistics import mean

from run_peak import ARMS, HOUR, admit, bind, cli, encode, extract, recorded, require
from audit_path import literal_table, literal_window


def literal_case(raw, case, lead):
    stale, changes = literal_window(raw["indoor"], case.finish, case.room, lead)
    origin = case.finish - (lead + 2) * HOUR
    device = raw["hvac"][origin]
    inputs = (Q(1), Q(raw["outdoor"][origin]["outside"]) - stale,
              (Q(device["power1"]) + Q(device["power2"])) / 1000,
              Q(device["supply"]) - Q(device["return"]))
    require((case.stale, case.changes, case.inputs) == (stale, changes, inputs), "literal UTC window, delay and measured origin")
    return max(max(changes), -min(changes)), inputs


def verify_fit(saved, train, raw, lead):
    solution = {}
    require(saved.keys() == train.keys(), "all room fits")
    for room, cases in train.items():
        card = saved[room]
        coefficients = tuple(map(Q, card["coefficients"]))
        require(len(coefficients) == 4 and card["training_roles"] == len(cases)
                and card["first_finish_utc"] == min(x.finish for x in cases).isoformat()
                and card["last_finish_utc"] == max(x.finish for x in cases).isoformat(), "training support and extent")
        stationarity = [Q(0)] * 4
        gram = [[Q(0)] * 4 for _ in range(4)]
        for c in cases:
            response, x = literal_case(raw, c, lead)
            residual = response - sum(k * x[i] for i, k in enumerate(coefficients))
            for i, a in enumerate(x):
                stationarity[i] += residual * a
                for j, b in enumerate(x):
                    gram[i][j] += a * b
        determinant = sum((-1)**sum(p[i] > p[j] for i in range(4) for j in range(i+1, 4))
                          * prod(gram[i][p[i]] for i in range(4)) for p in permutations(range(4)))
        require(stationarity == [0] * 4 and determinant > 0, "unique least squares via normal residuals and Gram rank")
        solution[room] = coefficients
    return solution


def canonical_scores(raw, days, lead, inherited, peak):
    table = {}
    for date, cases in days.items():
        rows = []
        for c in cases:
            actual, x = literal_case(raw, c, lead)
            fixed = [abs(sum(w * v for w, v in zip(inherited[c.room][h], x, strict=True))) for h in (1, 3, 6, 12)]
            signed_peak = sum(w * v for w, v in zip(peak[c.room], x, strict=True))
            rows.append((c.room, actual, (fixed[-1], max(fixed), (signed_peak + abs(signed_peak)) / 2), signed_peak < 0))
        table[date] = rows
    return table


def audit(bound, extracted, marker, result):
    plan, _, _, _, prior = bound
    train, groups, inherited, sources, columns = extracted
    require(all(result.get(k) == v for k, v in marker.items()) and result["admission"] == prior["admission"],
            "pinned first outcome and denominator")
    raw = {year: {kind: literal_table(paths[kind], fields) for kind, fields in columns.items()} for year, paths in sources.items()}
    lead, limit = plan["horizon_hours"], Q(plan["excursion_K"])
    budget = Q(plan["daily_error_budget"])
    fitted = verify_fit(result["fit"], train, raw["year1"], lead)
    scored = {part: canonical_scores(raw[year], groups[part], lead, inherited, fitted)
              for part, year in (("calibration", "year1"), ("full_transfer", "year2"))}
    scored["matched_transfer"] = {d: scored["full_transfer"][d] for d in groups["matched_transfer"]}
    require(set(result["scores"]) == set(scored) and set(result["thresholds"]) == set(ARMS), "complete periods and arms")
    calibration = scored["calibration"]
    n = len(calibration)
    rank = ((n+1) * budget.numerator) // budget.denominator
    matched = result["scores"]["matched_transfer"]
    primary = {}
    for j, arm in enumerate(ARMS):
        minima = sorted(min(row) for daily in calibration.values()
                        if (row := [s[j] for _, maximum, s, _ in daily if maximum > limit]))
        limit_score = 0 if rank == 0 else minima[rank-1] if rank <= len(minima) else None
        rank_check = {"n": n, "rank": rank, "strict_cutoff_K": limit_score,
                      "calibration_days_below_cutoff": len(minima) if limit_score is None else bisect_left(minima, limit_score)}
        require(encode(rank_check) == encode(result["thresholds"][arm]), "independent shared strict rank")
        for period, days in scored.items():
            def counts(rows):
                ordered = sorted(s[j] for _, _, s, _ in rows)
                bad = sorted(s[j] for _, maximum, s, _ in rows if maximum > limit)
                return [len(ordered), len(bad)] if limit_score is None else [bisect_left(ordered, limit_score), bisect_left(bad, limit_score)]

            day_counts = {date: counts(rows) for date, rows in days.items()}
            all_rows = [r for rows in days.values() for r in rows]
            calls, errors = counts(all_rows)
            per_room = {r: dict(zip(("declarations", "false"), counts([row for row in all_rows if row[0] == r]), strict=True))
                        for r in train}
            expectation = {"roles": len(all_rows), "days": len(days), "declarations": calls, "false_declarations": errors,
                           "days_with_declarations": sum(a != 0 for a, _ in day_counts.values()),
                           "days_with_false_declarations": sum(b != 0 for _, b in day_counts.values()),
                           "peak_MAE_K": mean(abs(s[j] - maximum) for _, maximum, s, _ in all_rows),
                           "negative_predictions_clipped": sum(x[3] for x in all_rows) if arm == "direct_peak" else 0,
                           "daily": day_counts, "by_room": per_room}
            require(encode(expectation) == encode(result["scores"][period][arm]), "independent day decisions and peak errors")
        primary[arm] = (matched[arm]["declarations"] > matched["endpoint"]["declarations"]
                        and Q(matched[arm]["days_with_false_declarations"], len(scored["matched_transfer"])) <= budget)
    require(result["primary_criterion_met"] == primary, "registered primary test")
    fit_count = sum(map(len, train.values()))
    total = sum(len(rows) for name in ("calibration", "full_transfer") for rows in scored[name].values())
    return {"status": "PASS", "hourly_bodies": sum(map(len, raw.values())), "literal_training_roles": fit_count,
            "literal_test_roles": total, "literal_future_hour_values": (fit_count + total)*lead,
            "full_rank_peak_fits": len(train), "strict_ranks": len(ARMS), "period_arms": len(scored)*len(ARMS)}


if __name__ == "__main__":
    args = cli()
    bound, freeze = bind()
    marker = admit(freeze, args.freeze_sha256)
    output = audit(bound, extract(bound), marker, recorded(marker, args.study_sha256))
    print(encode(output | {"study_sha256": args.study_sha256, "freeze_sha256": args.freeze_sha256}).decode(), end="")
