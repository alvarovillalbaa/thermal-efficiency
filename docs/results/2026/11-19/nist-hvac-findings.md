# Reported monthly heat-pump accounting

The pooled energy ratio and an unweighted monthly mean answer different
questions. This study reconstructs168 selected printed cells in Table6 of
Fanney et al., [DOI10.1115/1.4037815](https://doi.org/10.1115/1.4037815), from
[PMC](https://pmc.ncbi.nlm.nih.gov/articles/PMC5865221/) and extracted text on
page20 of the [NIST PDF](https://tsapps.nist.gov/publication/get_pdf.cfm?pub_id=921737).
These are normalized transcriptions by one assessor, not preserved publisher
bytes or acquired hourly measurements. Independent source review is pending.

## Complete denominator and result

The24 facility-month records generate48 mode cards and four pooled groups.
There are32 positive-input ratios,16 undefined0/0 ratios and one retained
zero-output/positive-input row: Y2May heating,0.0/2.4kWh. All32 defined ratios
overlap their printed COP under the specified independent half-last-digit
boxes. This checks printing compatibility, not measurement uncertainty.
All12 reported months remain in each sum; missing dates are tagged without
proration or filling. Ratios below are dimensionless. Brackets enclose exact
rationals by outward rounding to six decimal places, not confidence intervals.

| Period:mode | Input months | Pooled sumQ/sumE | Unweighted positive-input mean | Mean relative difference (%) | Naive all12 printed COP mean |
| --- | ---: | --- | --- | --- | --- |
| Y1:heat | 7 | [2.037351, 2.037352] | [2.058792, 2.058793] | [1.052410, 1.052411] | [1.200833, 1.200834] |
| Y1:cool | 8 | [2.927174, 2.927175] | [2.781635, 2.781636] | [-4.972000, -4.971999] | [1.852500, 1.852500] |
| Y2:heat | 8 | [2.261659, 2.261660] | [1.900167, 1.900168] | [-15.983504, -15.983503] | [1.265833, 1.265834] |
| Y2:cool | 9 | [4.344829, 4.344830] | [4.011381, 4.011382] | [-7.674593, -7.674592] | [3.010000, 3.010000] |

The electricity-weighted monthly mean equals the pooled ratio exactly in all
four groups. Excluding the Y2May heating input would change the selection;
the separate positive-output-only comparator is retained in the complete CSV.
The all12 comparator includes source zero placeholders and cannot represent a
pooled mode efficiency. These are descriptive within-period calculations;
no cross-year causal effect is estimated.

## Resistance boundary

Heating thermal load includes resistance heat; heating electricity includes its
consumption. Removing electricity alone increases the apparent ratio while
retaining the corresponding delivered heat. The second diagnostic subtracts
both under an explicit unity electrical-to-heat bookkeeping condition.

| Heating period | Q/(E-R), asymmetric boundary | (Q-R)/(E-R), conditional bookkeeping | R/E |
| --- | --- | --- | --- |
| Y1:heat | [2.935219, 2.935220] | [2.494515, 2.494516] | [0.305894, 0.305895] |
| Y2:heat | [2.432289, 2.432290] | [2.356845, 2.356846] | [0.070152, 0.070153] |

Neither diagnostic is compressor-only COP, a physical heater-removal experiment
or a saving. Auxiliary loads, controls and actual conversion/delivery are not
isolated. The26 boundary rows include all24 heating months and two pooled
periods; nine zero-remaining-input monthly cases remain undefined.

## Reproduction and preserved failures

- [Frozen protocol and source boundary](../../../../successors/reported-heatpump-v1/README.md),
  [exact report](../../../../successors/reported-heatpump-v1/results/study.json),
  [separate integer reconstruction](../../../../successors/reported-heatpump-v1/results/audit.json),
  [analysis](nist-hvac-analysis.json), [source cells](nist-hvac-source-cells.csv),
  [monthly cards](nist-hvac-monthly.csv), [groups](nist-hvac-groups.csv) and
  [resistance diagnostics](nist-hvac-resistance.csv).
- Twenty-four small controls pass per runtime; four exact study/audit replays
  pass across Python3.11/3.12. All12 complete-report corruptions are refused.
  Five derived artifacts, one literature transcription artifact and one
  literature dataset manifest pass FND checks and22 structured tamper refusals.
- The [first FND adapter failure](nist-hvac-fnd-initial-failure.json) is preserved
  with its initial checker and six byte-identical first artifacts. Unresolved
  rights cannot grant permitted uses; the corrected manifest asserts none and
  retains redistribution review. It does not establish new use permission.
- Native main replay/verification preserves1296 rows,862 feasible/434 infeasible,
  and31104 independently accounted intervals. Both22-test native suites pass,
  as do the30-comparison report and26 native contract envelopes. Of seven native
  checks attempted, six pass; the historical pilot refuses three source hashes
  already different at this turn's start. The [failure](nist-hvac-native-checks.json)
  and [disposition](nist-hvac-native-disposition.json) are preserved. Historical
  pilot exact replay is not verified. Historical receipt writers are captured
  in memory or avoided via the verifier callable; protected receipts stay intact.
- The [hourly intake](../../../../successors/nist-hvac-intake-v1/README.md)
  preserves five failed curl requests, a Node DNS failure and browser MIME
  refusals. Official GitHub discovery found website/hash metadata, not the
  measurement bodies. No hourly dataset or original metadata body was acquired.
- [Owner verification](nist-hvac-verification.json) and
  [portfolio checkpoint](../../../../../docs/results/2026/11-19/nist-hvac-verification.json)
  record the preservation and proof boundary. Storage Guard blocks source
  export/fresh installation; no environment, Git publication or deployment.

The source describes one facility in two nonmatched test periods. Weather,
ventilation, thermostat, resistance rating and dehumidification configuration
changed. Reported subsystem totals have gaps and do not cover every HVAC load.
No complete-year SPF, whole-building efficiency, native map admission, climate
transfer, empirical validation or operating authority follows. The earlier
synthetic studies and rejected surrogate remain unchanged.
