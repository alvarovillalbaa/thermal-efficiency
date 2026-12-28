"""Reconstruct literal path outcomes and audit chronological admission decisions."""

from collections import Counter, defaultdict
from fractions import Fraction as Q
from hashlib import sha256
from itertools import product
import json
import sys

from run_budget import ARMS, FAMILIES, admit, bind, cli, encode, extract, recorded, require
from audit_peak import HOUR, literal_case, literal_table


def replay(eligible, months, cap, style, feedback, delay):
    history = defaultdict(list)
    rejects = defaultdict(Counter)
    accepted = defaultdict(list)
    peak = Counter()
    path = []

    for target, room, crossing in eligible:
        issue = target - 12 * HOUR
        day = target.date().isoformat()
        month = day[:7]
        existing = history[month]
        known_bad = {d for t, d, bad in existing if t <= issue and bad}
        pending = {d for t, d, _ in existing if t > issue}
        used = known_bad | pending
        if style != "unrestricted" and day in known_bad:
            verdict = "confirmed_false_day"
        elif ((style == "observed_only" and len(known_bad) >= cap)
              or (style == "reserved" and day not in used and len(used) >= cap)):
            verdict = "budget"
        else:
            verdict = "declare"
            correct = crossing is None
            observed = target if correct or feedback == "endpoint" else issue + crossing * HOUR
            accepted[month].append((day, correct))
            existing.append((observed + delay * HOUR, day, not correct))
            peak[month] = max(peak[month], len(used | {day}))
            require(style != "reserved" or len(used | {day}) <= cap,
                    "every pending accepted target day fits under the cap")
        rejects[month][verdict] += 1
        path.append([target.isoformat(), room, verdict])

    monthly = {}
    for month in months:
        cases = accepted[month]
        wrong_days = {d for d, correct in cases if not correct}
        monthly[month] = {
            "declare": len(cases),
            "correct_inside": sum(correct for _, correct in cases),
            "false_inside": sum(not correct for _, correct in cases),
            "days_with_declarations": len({d for d, _ in cases}),
            "days_with_false_declarations": len(wrong_days),
            "confirmed_false_day": rejects[month]["confirmed_false_day"],
            "budget": rejects[month]["budget"],
            "peak_committed_days": peak[month],
        }
    summary = {k: sum(monthly[m][k] for m in months) for k in monthly[months[0]] if k != "peak_committed_days"}
    return {"eligible": len(eligible), "totals": summary, "months": monthly,
            "decision_sha256": sha256(json.dumps(path, separators=(",", ":")).encode()).hexdigest(),
            "all_months_within_cap": all(m["days_with_false_declarations"] <= cap for m in monthly.values())}


def check(context, extracted, marker, captured):
    plan, _, _, prior, monthly = context
    days, lead, limit, cards, peak, sources, columns = extracted
    raw = {name: literal_table(sources[name], fields) for name, fields in columns.items()}
    rows = []
    for day, cases in days.items():
        for c in cases:
            _, inputs = literal_case(raw, c, lead)
            early = [i for i, step in enumerate(c.changes, 1) if not -limit <= step <= limit]
            fixed = [abs(sum(a*b for a, b in zip(cards[c.room][h], inputs, strict=True)))
                     for h in (1, 3, 6, 12)]
            direct = sum(a*b for a, b in zip(peak[c.room], inputs, strict=True))
            rows.append((c.finish, c.room, min(early, default=None), (fixed[-1], max(fixed), max(0, direct))))
    rows.sort()
    months = sorted({day[:7] for day in days})
    cap = plan["budget_false_target_days_per_utc_month"]
    roster = {"target_days": len(days), "room_hours": len(rows), "months": months,
              "first_issue_utc": (rows[0][0] - lead * HOUR).isoformat(),
              "last_issue_utc": (rows[-1][0] - lead * HOUR).isoformat()}
    require(all(captured.get(k) == v for k, v in marker.items()) and captured["status"] == "PASS" and
            len({(t, r) for t, r, _, _ in rows}) == 6336 and len(days) == 132 and
            captured["cap"] == cap and captured["roster"] == roster, "same pinned timeline and row denominator")
    expected_modes = set(product(plan["feedback"], plan["extra_label_delay_h"], plan["controllers"]))
    require(captured["cards"].keys() == {f"{s}:{f}" for s, f in product(ARMS, FAMILIES)},
            "complete policy roster")
    counts = Counter()
    for column, score in enumerate(ARMS):
        for family in FAMILIES:
            card = captured["cards"][f"{score}:{family}"]
            eligible = []
            for target, room, breach, values in rows:
                month = target.strftime("%m")
                if family == "pooled_month_room":
                    levels = prior["scores"][score]["month_room"]["year1_selection"]["thresholds_K"]
                else:
                    levels = monthly["scores"][score]["by_month"][month]["year1_cutoffs_K"]
                threshold = levels[month + ":" + room]
                if threshold is not None and values[column] <= Q(threshold):
                    eligible.append((target, room, breach))
            require(replay(eligible, months, cap, "unrestricted", "endpoint", 0) == card["unrestricted"],
                    "unrestricted literal replay")
            require(card["controllers"].keys() == {f"{a}:{b}:{c}" for a, b, c in expected_modes},
                    "complete guard timing grid")
            counts["unrestricted_replays"] += 1
            for clock, extra, style in sorted(expected_modes):
                reported = card["controllers"][f"{clock}:{extra}:{style}"]
                checked = replay(eligible, months, cap, style, clock, extra)
                require(checked == reported and (style != "reserved" or checked["all_months_within_cap"]),
                        "literal decision digest, timing, totals and cap")
                counts["guarded_replays"] += 1
                counts["eligible_decisions_checked"] += len(eligible)
    return {"status": "PASS", **counts, "literal_room_hours_checked": len(rows),
            "literal_path_hours_checked": lead * len(rows)}


if __name__ == "__main__":
    args = cli()
    context, method = bind()
    marker = admit(method, args.freeze_sha256)
    saved = recorded(marker, args.study_sha256)
    status = check(context, extract(context), marker, saved)
    sys.stdout.buffer.write(encode(status | {"freeze_sha256": args.freeze_sha256, "study_sha256": args.study_sha256}))
