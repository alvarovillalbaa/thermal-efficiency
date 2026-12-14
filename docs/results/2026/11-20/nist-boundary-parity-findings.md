# Reported-day proration and selected electrical boundaries

Version `en04/nist-boundary-parity/1.0.0`,2026-11-20. Computational status PASS
does not mean all source pairs agree. The [protocol](../../../../successors/nist-boundary-parity-v1/protocol.json),
[study](../../../../successors/nist-boundary-parity-v1/results/study.json),
[independent reconstruction](../../../../successors/nist-boundary-parity-v1/results/audit.json)
and [verification](nist-boundary-parity-verification.json) retain the full matrix.

The new question compares selected Table3 and Table6 values from Fanney et al.,
*Small Changes Yield Large Results at NIST's Net-Zero Energy Residential Test
Facility*,[NIST PDF](https://tsapps.nist.gov/publication/get_pdf.cfm?pub_id=921737),
[DOI](https://doi.org/10.1115/1.4037815). Table3 text is printed page17 and Table6
page20. All143 selected new Table3 numeric tokens and168 parent Table6 tokens
remain;13 typed Year1 dehumidifier absences are separate from numeric cells.
Both normalized orientations share one assessor and source text channel.

The original PDF/HTML/hourly bodies could not be saved. Browser/native hosts
were unavailable;PMC returned a browser check and no challenge was bypassed.
Screenshot commands supplied text references without visible rasters. The
[source review](../../../../successors/nist-boundary-parity-v1/source-review.json)
therefore retains body authenticity,visual and independent human review as
unverified. No new measurement or facility was acquired.

## Full comparison,including the unmatched pair

All96 matched metric/year/month pairs remain. Under the declared independent
nonnegative closed ±0.05kWh printing boxes,95 pairs overlap and one pair is
disjoint. Overlap is conditional non-refutation,not source equality,measurement
uncertainty or proof of a common rounding mechanism.

The reported-day factors are31/26 for August2013,31/28 for October2015 and31/30
for January2016. All12 comparisons in these three gap months overlap after
the modeled adjustment. The other84 comparisons have83 overlaps and one
disjoint pair. These factors use explicit dated footnotes;section3.3 extracted
prose reverses the missing-day totals. The discrepancy remains unresolved.
No actual missing-hour mask or raw preprocessing algorithm was recovered.

The unreconciled pair is Year1 November delivered heating:Table3 prints830.4kWh
and Table6 prints832.1kWh. No gap is reported for that month;the nominal
residual is−1.7kWh and its conditional box is[−1.8,−1.6]kWh. This declared model
does not reconcile the pair. No source token was changed and no cause is
assigned. Source clarification and original records are needed to distinguish
transcription,load definitions,processing,typography or metrology.

Year1 September cooling electricity differs by−0.1kWh;its closed boxes touch
at a boundary and are retained as overlap. All11 annual-versus-month-sum
checks overlap,while nominal printed annual-minus-sum differences range from
0 to0.3kWh. Printed annual values and summed months remain separate bases.
Year2 runs February2015–January2016;the July–June display is not chronology.

## Selected electrical groups change the descriptive contrast

The following uses the printed annual entries. Nominal percentages are shown
as outward decimal brackets;the wider final column propagates the conditional
printing boxes. Exact rationals and both aggregation bases are in the
[analysis](nist-boundary-parity-analysis.json) and [contrast table](nist-boundary-parity-period-contrasts.csv).

| Selected electrical group | Y1 kWh | Y2 kWh | Y1−Y2 kWh | Nominal decrease % | Conditional decrease % box |
| --- | ---: | ---: | ---: | --- | --- |
| Heat-pump heating + cooling | 6263.4 | 4537.5 | 1725.9 | [27.555321,27.555322] | [27.552568,27.558075] |
| Add whole-house dehumidifier | 6263.4 | 5002.6 | 1260.8 | [20.129642,20.129643] | [20.125971,20.133313] |
| Add heat-recovery ventilator | 6784.6 | 5414.0 | 1370.6 | [20.201633,20.201634] | [20.196920,20.206346] |

The summed-month decreases are1726.0,1260.9 and1370.8kWh,respectively.
All12 boundary cards,36 component cards and six contrasts remain. Year1
whole-house dehumidifier contribution is structurally zero under the stated
configuration;the absent row is not a zero measurement. Dedicated heat-pump
dehumidification is already within the cooling boundary,and resistance is
already within heating electricity. Neither is added a second time.

These groups are not demonstrated exhaustive whole-HVAC/building boundaries.
No thermal numerator or new COP is constructed. Weather,service,ventilation,
controls,heater ratings,dehumidification and periods differ,so the decreases
do not establish causal savings,matched-service efficiency or native calibration.

## Verification and remaining work

Twenty source-free controls pass per runtime. Primary rational row parsing and
separate scaled-integer month parsing agree on311 numeric literal cells and13
typed absences. The auditor rebuilds24 calendars,96 comparisons,11 annual
checks,12 boundaries and six contrasts without importing the new primary.
Four exact study/audit phase replays pass across Python3.11/3.12. The written
accounting,source assessor,Fraction and serialization remain shared;this is
not a formal proof assistant or independent source/human review.

Twelve actual complete-report corruptions are refused. Seven derived FND-01
artifacts pass21 hash/producer/unit tamper refusals,granting no data-use rights.
Seven complete CSV tables reopen509 rows and6,470 cells. The first prefreeze
intake failed on an incorrect parent-schema assumption;its receipt remains
alongside the corrected receipt and [deviation](../../../../successors/nist-boundary-parity-v1/deviation.md).
No scientific outcome was exposed by that failed intake.

Six native checks pass:22 unit tests per runtime,main replay of1296 rows
(862 feasible,434 infeasible),30 report comparisons,31,104 independently
accounted intervals and26 FND envelopes. The historical pilot source-hash
refusal and failed surrogate remain unchanged. The new table study does not
repair or calibrate the invented equipment maps.

The [workspace receipt](../../../../../docs/results/2026/11-20/nist-boundary-parity-verification.json)
checks416 old owner files and15 frozen files by hash,bytes and nanosecond
timestamp,plus the previous portfolio bindings,23 nonowner statuses and96
Git identity fields. Root18 unit tests and all24 `git diff --check` pass.

Next:authenticate original publication/body bytes,obtain source clarification
for the unreconciled pair and dated-gap discrepancy,and independently review
source/rights. Empirical identification requires supported thermal/electrical
time-series,service boundaries and missingness metadata. Physical validation,
causal attribution and downstream admission remain open. Storage Guard still
fails;no install,source export or fresh-install proof was attempted. No commits,
publication,hardware action,operating authority or recovered-laptop merge.
