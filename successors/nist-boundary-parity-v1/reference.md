# Printed-table comparisons under explicit coverage and energy boundaries

Primary source:Fanney et al.,*Small Changes Yield Large Results at NIST's
Net-Zero Energy Residential Test Facility*,
[DOI10.1115/1.4037815](https://doi.org/10.1115/1.4037815),
[NIST-hosted PDF](https://tsapps.nist.gov/publication/get_pdf.cfm?pub_id=921737).
The web adapter's extracted Table3text(printed17/zero-based16),Table6text
(printed20/zero-based19),footnotes and sections2.2-2.4/3.0-3.4were read.
Original body bytes and visible screenshot rasters were unavailable. Captures
are normalized source-text transcriptions,not publisher files or independent
human review. The [source record](source-review.json) preserves access failures,
selection,shared assessor and unresolved rights/metrology boundaries.

## What is being compared

Table3covers prorated monthly facility/end-use quantities. Table6subsystem
quantities are not prorated. Eleven selected metric/year rows in Table3have
12months plus a printed annual entry:143numeric tokens. Whole-house
dehumidifier electricity has only a Year2row;the13Year1NAentries in the
month-oriented capture are typed absence,not numerical source cells. Reuse
all168selected Table6tokens from the [parent](../reported-heatpump-v1/reference.md).
Only four energy/load metrics are mapped across tables,for96comparisons.
Matching labels motivate the comparison hypothesis,without proving identical
underlying load definitions when a mismatch remains.

The source periods are July2013-June2014 and February2015-January2016. Both
tables display July-June columns,which is not Year2chronology. Compute each
actual calendar month explicitly. The dated footnotes identify five August2013
dates,three October2015dates and one January2016date. Section3.3extracted prose
instead reverses the period totals as four/five;retain that discrepancy rather
than infer a unique actual missing-hour mask.

## Conditional reported-day proration and print boxes

For full calendar days D and gdistinct reported missing dates,use f=D/(D−g).
The three modeled factors are31/26,31/28 and31/30;other months use1. This is
a declared reported-day hypothesis consistent with the paper's description,
not a recovered raw-data preprocessing algorithm. Do not edit any source token.
Retain raw residual a−b and modeled residual a−f*b separately.

For every printed energy value xuse the conditional representation box
B(x)=[max(0,x−0.05),x+0.05]kWh,including printed integer-form zero. The
modeled residual interval is

```text
[B(a).low−f*B(b).high, B(a).high−f*B(b).low].
```

It intersects zero iff the two conditional boxes overlap. This non-refutation
does not prove a shared exact value or rounding convention;boundary-touching
boxes are retained. A disjoint interval says only that this proration/box
comparison does not reconcile the printed pair. It does not identify whether
load semantics,typography,transcription,processing or measurement causes it.
These boxes are not sensor error,covariance,confidence or coverage intervals.

For each selected Table3row,compare its printed annual box with the sum of all
12independent monthly boxes,retaining nominal annual-minus-sum differences.
Do not silently replace an annual entry by a monthly sum. Both aggregation
bases carry separately into the electrical-boundary calculation.

## Selected electrical groups and period contrasts

Declare three nested groups:heat-pump heating+cooling;add whole-house
dehumidifier electricity;then add heat-recovery ventilator electricity. Dedicated
heat-pump dehumidification is already within the source heat-pump boundary.
Resistance is a heating-electricity subterm and is never added again. Year1
whole-house dehumidifier contribution is structurally zero only under the stated
configuration;its absent source row is not a measured zero. Keep this distinction
in every component card. No thermal numerator or new COPis synthesized.

These selected end-use sums are not demonstrated exhaustive HVAC/building
denominators. For positive Year1box,[Alo,Ahi]and Year2[Blo,Bhi],the descriptive
energy decrease is [Alo−Bhi,Ahi−Blo]and relative decrease is
[1−Bhi/Alo,1−Blo/Ahi]. Keep nominal values,both aggregation bases and all six
contrasts. Different weather,service,controls,ventilation,heater ratings and
dehumidification configurations prevent interpreting a period decrease as causal
savings,matched-service efficiency or calibration of an invented equipment map.

The primary parses row-oriented TSVand exact rational decimals. The auditor
parses month-oriented CSVinto decikWh/centi-COPintegers,checks all311numeric
literal parities and13typed absences,rebuilds calendars with date arithmetic,
and independently reconstructs the full matrix. Source assessor/channel,
Fraction arithmetic,serialization and written accounting are shared explicitly;
this is neither source authentication,an independent arithmetic library,a formal
proof checker nor physical validation. All prior source/native failures remain.
