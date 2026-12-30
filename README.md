# thermal-efficiency

<!-- project-family:start -->
> **Project family:** [Engineering Research](https://github.com/alvarovillalbaa#engineering-research) · **Area:** Energy
<!-- project-family:end -->

Use the [source register](SOURCES.md) for new work. Run `python3 -B successors/source-layout-v2/study.py replay` to check the [version 2 study](successors/source-layout-v2/README.md). Before running historical commands below, [stage the published layout](docs/runbooks/frozen-replay.md). Commands that need Git use the pinned revision in the guide.

Last updated: 2026-12-04

EN-04: offline thermal-system comparison SDK for heating, cooling and a 60°C
process loop. Python 3.11+; execution needs only the standard library.

Use the [portable export launcher](tools/README.md) to replay archived
verification commands on systems with a different temporary directory.

At 2 °F of weather transport per site, nine NREL runtime comparisons
can reverse by 1.18333 percentage points each. Including a tenth
lowers the best margin to 0.01667 points. With fixed site mean
temperatures, six pairs reach 0.275 points and seven reach 0.0875.
[Findings](docs/results/2026/12-04/nrel-fleet-weather-margin-findings.md) ·
[Verification](docs/results/2026/12-04/nrel-fleet-weather-margin-verification.json)

At a two-pixel raster allowance and a 6 °F caliper, all 27-pair
guaranteed-temperature matchings show +23.24 to +65.54 kWh per
outage day for outdoor-unit and auxiliary electricity. Admitting every
temperature-compatible pairing makes the sign uncertain at 27 pairs.
[Findings](docs/results/2026/12-03/nrel-site2-weather-pairs-findings.md) ·
[Verification](docs/results/2026/12-03/nrel-site2-weather-pairs-verification.json)

At least 67.9% of Site 2's winter auxiliary electricity in NREL
Figure 37 falls within the reported compressor outage across both
winter cutoffs and all registered raster allowances.
[Findings](docs/results/2026/12-03/nrel-site2-outage-energy-findings.md) ·
[Verification](docs/results/2026/12-03/nrel-site2-outage-energy-verification.json)

The extra 55–60 °F bin can account for Site 2's Figure 41 residual
under its nominal 20 kW cap. At two pixels of raster allowance a
joint fit assigns about 196 kWh and 22.8 hours to the warm bin.
At one pixel the plotted runtime cannot match Table 11.
[Findings](docs/results/2026/12-03/nrel-warm-bin-residual-findings.md) ·
[Verification](docs/results/2026/12-03/nrel-warm-bin-residual-verification.json)

Digitizing the NREL heating and defrost panels raises the count to seven
strict runtime-to-electricity reversals under the matched mode boundary.
Site 2's plotted heating subtotal stays at least 153.46 kWh below the
Table 11 interval at the largest raster allowance.
[Findings](docs/results/2026/12-03/nrel-figure41-resistance-findings.md) ·
[Verification](docs/results/2026/12-03/nrel-figure41-resistance-verification.json)

In the NREL winter summary, 12 of 55 electric site pairs have
opposite orders by auxiliary-on time and heating electricity
share. Three reversals survive any split of reverse-cycle
electricity, and two more follow from the authors' description
of Site 4's defrost resistance use.
[Findings](docs/results/2026/12-03/nrel-auxiliary-energy-share-findings.md) ·
[Verification](docs/results/2026/12-03/nrel-auxiliary-energy-share-verification.json)

With modeled weather redistribution of 2 °F per site and a
uniform fleet average, ten of 55 NREL auxiliary-runtime
comparisons can reverse simultaneously through all display
rounding. Fixing every site's mean at 20 °F lowers the maximum
to seven.
[Findings](docs/results/2026/12-03/nrel-fleet-weather-reversals-findings.md) ·
[Verification](docs/results/2026/12-03/nrel-fleet-weather-reversals-verification.json)

At a 2 °F displacement from equal temperature-bin weights,
one common weather mixture can reverse at most four NREL
auxiliary-runtime comparisons under all permitted rounding.
Seven pairs can reverse when tested individually.
[Findings](docs/results/2026/12-03/nrel-joint-weather-reversals-findings.md) ·
[Verification](docs/results/2026/12-03/nrel-joint-weather-reversals-verification.json)

At a displacement budget of 2 °F per site, different temperature mixes
can reverse 13 of 55 NREL auxiliary-runtime comparisons throughout the
display rounding range while the pooled mix stays uniform. Holding both
site means at 20 °F leaves five robust reversals.
[Findings](docs/results/2026/12-03/nrel-paired-weather-mismatch-findings.md) ·
[Verification](docs/results/2026/12-03/nrel-paired-weather-mismatch-verification.json)

At an average bin-centre displacement of 0.5 °F from the
equal-temperature mixture, three of 55 NREL auxiliary-runtime
comparisons can reverse through the full rounding range.
At 2 °F, seven can reverse and 48 retain the original order.
[Study](successors/nrel-auxiliary-weather-radius-v1/README.md) ·
[Findings](docs/results/2026/12-03/nrel-auxiliary-weather-radius-findings.md) ·
[Verification](docs/results/2026/12-03/nrel-auxiliary-weather-radius-verification.json)

Equal weighting across six outdoor-temperature bins reverses two
of 55 NREL comparisons of auxiliary heating runtime. Forty keep
their order across every common bin mixture, and 13 reverse
between individual bins. The result uses the published runtime summary.
[Findings](docs/results/2026/12-02/nrel-auxiliary-weather-findings.md) ·
[Verification](docs/results/2026/12-02/nrel-auxiliary-weather-verification.json)

Eight of eleven NREL field heating ledgers reconcile within the
printed rounding intervals. The other three need source-level
review. Adding reported reverse-cycle electricity with zero
useful heat credit moves Site 5 below a diagnostic COP of 2.0.
[Findings](docs/results/2026/12-02/nrel-field-cop-boundary-findings.md) ·
[Verification](docs/results/2026/12-02/nrel-field-cop-boundary-verification.json)

With positive breach-alert delays, three late confirmations
are necessary for the monthly pool to beat daily reservations
with no additional false calls. A tape with 15 accumulated
confirmation hours gives 22 versus 21 correct calls and ten
false calls each.
[Study](successors/nist-room-confirmation-cost-v1/README.md) ·
[Findings](docs/results/2026/12-02/nist-room-confirmation-cost-findings.md) ·
[Verification](docs/results/2026/12-02/nist-room-confirmation-cost-verification.json)

With positive alert delays and variable confirmations, both room-hour
allocations can win at ten false calls each. Daily minus shared correct
calls ranges from −13 to +19. With fully variable timing, the equal-false
range is −21 to +19.
[Study](successors/nist-room-feedback-tradeoff-v1/README.md) ·
[Findings](docs/results/2026/12-02/nist-room-feedback-tradeoff-findings.md) ·
[Verification](docs/results/2026/12-02/nist-room-feedback-tradeoff-verification.json)

With variable positive breach-alert delays, daily reservations
retain seven more correct calls when confirmations are immediate.
When confirmations also vary, the daily advantage ranges from
18 fewer to 19 more correct calls on the shared delivery tape.
[Study](successors/nist-room-variable-feedback-v1.0.1/README.md) ·
[Findings](docs/results/2026/12-02/nist-room-variable-feedback-findings.md) ·
[Verification](docs/results/2026/12-02/nist-room-variable-feedback-verification.json)

For the direct peak forecast with separate Year 1 cutoffs, any
positive delay in first-breach alerts through 24 hours makes
the daily allocation retain more correct calls and no more false
calls across all confirmation delays. With both delays zero,
the shared pool retains 26 correct calls versus 20 under the
daily allocation.
[Study](successors/nist-room-dual-feedback-delay-v1/README.md) ·
[Findings](docs/results/2026/12-02/nist-room-dual-feedback-delay-findings.md) ·
[Verification](docs/results/2026/12-02/nist-room-dual-feedback-delay-verification.json)

With the same four-false-room-hour monthly cap, reserving two
per NIST target day retains 20 correct calls versus 13 under
one monthly pool with endpoint feedback. Reporting the first
observed breach reverses the order, with 26 correct calls
for the shared pool versus 20 for per-day allocation.
[Study](successors/nist-room-hour-budget-v1/README.md) ·
[Findings](docs/results/2026/12-02/nist-room-hour-budget-findings.md) ·
[Verification](docs/results/2026/12-02/nist-room-hour-budget-verification.json)

Reserving slots for unresolved Year 2 NIST forecasts holds the
two-false-day monthly cap in all 36 variants. Counting only known
errors exceeds it in 11. For the direct peak rule, first-breach
feedback lowers false room-hours from 48 to 17 and correct ones
from 64 to 55.
[Study](successors/nist-room-causal-budget-v1/README.md) ·
[Findings](docs/results/2026/11-28/nist-room-causal-budget-findings.md) ·
[Verification](docs/results/2026/11-28/nist-room-causal-budget-verification.json)

Year 1 thresholds by month and room raise correct endpoint
declarations from 12 to 46 on the matched Year 2 NIST days,
with false declarations on eight February days. The pooled
13-day budget passes. No monthly-capped rule stays within
every Year 2 monthly allowance.
[Findings](docs/results/2026/11-28/nist-room-calendar-budget-findings.md) ·
[Verification](docs/results/2026/11-28/nist-room-calendar-budget-verification.json)

In matched Year 2 NIST months, forecasting the 12-hour peak directly
cuts mean absolute error from 0.454 to 0.300 K. All 14 of its inside
declarations still encounter an excursion. The maximum of four frozen
forecasts produces five declarations with one false.
[Study](successors/nist-room-peak-forecast-v1/README.md) ·
[Findings](docs/results/2026/11-28/nist-room-peak-forecast-findings.md) ·
[Verification](docs/results/2026/11-28/nist-room-peak-forecast-verification.json)

In the matched Year 2 NIST months, 989 of 2,469 twelve-hour
room temperature excursions recover by the final hour. Calibrating
against all hourly readings leaves 30 inside declarations, of which
18 still encounter an excursion.
[Study](successors/nist-room-path-gate-v1/README.md) ·
[Findings](docs/results/2026/11-28/nist-room-path-gate-findings.md) ·
[Verification](docs/results/2026/11-28/nist-room-path-gate-verification.json)

A Year 1-calibrated one-hour excursion rule issues 245 inside
declarations in 94 of 132 matched Year 2 days. Four are false,
one per day. The earlier joint bands abstain on the same roles.
[Study](successors/nist-room-excursion-gate-v1/README.md) ·
[Findings](docs/results/2026/11-28/nist-room-excursion-gate-findings.md) ·
[Verification](docs/results/2026/11-28/nist-room-excursion-gate-verification.json)

With ±5 µK of independent reading error, the unchanged 19 h
schedules with 138 and 139 added readings tolerate only ±27 and
±48 µK of room-constant bias. The archived 18 h schedule retains
±150 µK of bias allowance at its full ±77 µK independent radius.
[Study](successors/nist-room-radiant-mixed-error-v1/README.md) ·
[Findings](docs/results/2026/11-27/nist-room-radiant-mixed-error-findings.md) ·
[Verification](docs/results/2026/11-27/nist-room-radiant-mixed-error-verification.json)

The NIST Year 2 schedule with 138 added reads at 19 h spacing
tolerates ±358 µK of constant bias per room. The archived 18 h
schedule tolerates ±1,201 µK under the same bias assumption.
[Study](successors/nist-room-radiant-bias-v1/README.md) ·
[Findings](docs/results/2026/11-27/nist-room-radiant-bias-findings.md) ·
[Verification](docs/results/2026/11-27/nist-room-radiant-bias-verification.json)

The exact maximum for NIST Year 2 UTC alignment 0 at 19 h between
added requests is ±5 µK of independent post-screening input error.
At that radius at least 138 added requests are required.
[Study](successors/nist-room-radiant-radius-v1/README.md) ·
[Findings](docs/results/2026/11-27/nist-room-radiant-radius-findings.md) ·
[Verification](docs/results/2026/11-27/nist-room-radiant-radius-verification.json)

On NIST Year 2 UTC alignment 0, the archived 19 h schedule fails at
±1 µK of independently perturbed radiant inputs, and every 19 h schedule
fails at ±6 µK. The archived 18 h schedule passes at ±77 µK. These
radii apply after screening and quantization in the frozen model.
[Study](successors/nist-room-radiant-robustness-v1/README.md) ·
[Findings](docs/results/2026/11-27/nist-room-radiant-robustness-findings.md) ·
[Verification](docs/results/2026/11-27/nist-room-radiant-robustness-verification.json)

The remaining Year 2 alignment now has an exact 19 h maximum spacing
between additional radiant reads. Its 140-read witness meets both
rooms' limits. The common maximum across all four calendars is 13 h.
[19 h study](successors/nist-room-radiant-19h-v1/README.md) ·
[18 h study](successors/nist-room-radiant-tail-spacing-v1/README.md) ·
[Findings](docs/results/2026/11-27/nist-room-radiant-19h-findings.md) ·
[Verification](docs/results/2026/11-27/nist-room-radiant-19h-verification.json)

Across all four NIST test calendars, the largest feasible minimum
spacing between added radiant reads is 13 h with the baseline retained.
A hard 20 h separation is infeasible in both Year 2 alignments.
[Study](successors/nist-room-radiant-spacing-v1/README.md) ·
[Findings](docs/results/2026/11-27/nist-room-radiant-spacing-findings.md) ·
[Verification](docs/results/2026/11-27/nist-room-radiant-spacing-verification.json)

Keeping the December-trained radiant schedule, the exact hindsight minima
are 0, 18, 74 and 85 extra shared reads across four calendars. A trigger
selected in December passes five of eight room comparisons. Year 2 still
exceeds the forecast error limits.
[Study](successors/nist-room-radiant-topup-v1/README.md) ·
[Findings](docs/results/2026/11-27/nist-room-radiant-topup-findings.md) ·
[Verification](docs/results/2026/11-27/nist-room-radiant-topup-verification.json)

A December-trained shared request tree passes two of eight test
comparisons at one read per two-hour block. Its worst p95 increase
against hourly readings falls to 24.689 mK in Year 1 and rises to
49.792 mK in Year 2 versus the original trigger.
[Study](successors/nist-room-radiant-risk-v1/README.md) ·
[Findings](docs/results/2026/11-27/nist-room-radiant-risk-findings.md) ·
[Verification](docs/results/2026/11-27/nist-room-radiant-risk-verification.json)

Between unchanged radiant requests, the selected decaying residual
lowers the worst one-hour MAE increase to 11.090 mK and raises the
worst p95 increase to 56.025 mK. No tested card or continuous blend
with the driver forecast meets both limits.
[Study](successors/nist-room-radiant-innovation-v1.0.1/README.md) ·
[Findings](docs/results/2026/11-27/nist-room-radiant-innovation-findings.md) ·
[Verification](docs/results/2026/11-27/nist-room-radiant-innovation-verification.json)

With hindsight, one shared radiant request per two-hour block meets
both rooms' error limits in all four year and clock alignments.
The smallest common allowance factor is bounded between 61.855%
and 74.680%. The schedules use realized errors.
[Study](successors/nist-room-radiant-shared-v1/README.md) ·
[Findings](docs/results/2026/11-26/nist-room-radiant-shared-findings.md) ·
[Verification](docs/results/2026/11-26/nist-room-radiant-shared-verification.json) ·
[Corrected audit](successors/nist-room-radiant-shared-v1/audit-v1.0.1/README.md)

A causal trigger reads radiant temperature on about half of scored
issues. Its worst one-hour penalties against hourly radiant are
15.157 mK MAE and 38.338 mK p95, above the limits of 10 and 20 mK.
Separate hindsight minima stay within both limits.
[Study](successors/nist-room-radiant-trigger-v1/README.md) ·
[Findings](docs/results/2026/11-26/nist-room-radiant-trigger-findings.md) ·
[Verification](docs/results/2026/11-26/nist-room-radiant-trigger-verification.json)

Only hourly radiant updates meet the registered 10 mK MAE and
20 mK p95 margins for one-hour forecasts across both NIST rooms and
years. At six hours, the driver-only control stays within those
margins even with no radiant reads.
[Study](successors/nist-room-radiant-cadence-v1/README.md) ·
[Findings](docs/results/2026/11-26/nist-room-radiant-cadence-findings.md) ·
[Verification](docs/results/2026/11-26/nist-room-radiant-cadence-verification.json)

Using issue weather, HVAC and air history without radiant readings
lowers six-hour MAE against persistence by 5.70–8.89 mK across both
NIST rooms and years. At one hour, adding these drivers to a delayed
radiant-air gap meets the paired improvement criterion in one of four
room-year tests.
[Study](successors/nist-room-radiant-drivers-v1/README.md) ·
[Findings](docs/results/2026/11-26/nist-room-radiant-drivers-findings.md) ·
[Verification](docs/results/2026/11-26/nist-room-radiant-drivers-verification.json)

With one hour of additional radiant delay, reconstructing the
radiant-air gap lowers one-hour MAE versus carrying forward the
old reading in all four room-year tests. It beats the training-mean
gap only in Year 2, so the primary criterion fails.
[Study](successors/nist-room-radiant-delay-v1/README.md) ·
[Findings](docs/results/2026/11-26/nist-room-radiant-delay-findings.md) ·
[Verification](docs/results/2026/11-26/nist-room-radiant-delay-verification.json)

Measured radiant-sensor readings lower one-hour room-air MAE
against the base and filtered-air models in both NIST rooms and
years. Six-hour MAE falls against persistence in all four cases,
with higher p95 error in two.
[Study](successors/nist-room-radiant-v1/README.md) ·
[Findings](docs/results/2026/11-26/nist-room-radiant-findings.md) ·
[Verification](docs/results/2026/11-26/nist-room-radiant-verification.json)

A passive slow state raises one-hour error in both NIST rooms and
test years. It improves six-hour propagation relative to the fitted
base model. Persistence has lower six-hour MAE in all four comparisons.
[Study](successors/nist-room-thermal-memory-v1/README.md) ·
[Findings](docs/results/2026/11-26/nist-room-thermal-memory-findings.md) ·
[Verification](docs/results/2026/11-26/nist-room-thermal-memory-verification.json)

Reciprocal room exchange at equal assumed capacities raises one-hour
main-bedroom MAE by 1.093 mK in Year 1 and 4.057 mK in Year 2.
The fitted exchange is positive, but improvement does not repeat
across both rooms and years. At a gap of at least 1 K, Year 2
living-room MAE falls by 0.790 mK and bedroom MAE rises by 7.945 mK.
[Study](successors/nist-room-coupling-v1/README.md) ·
[Findings](docs/results/2026/11-25/nist-room-coupling-findings.md) ·
[Verification](docs/results/2026/11-25/nist-room-coupling-verification.json)

After a one-hour feedback-release lag, residual corrections chosen in Year 1
lower Year 2 timely-driver one-hour MAE by 5.608 mK in the NIST living room
and 4.237 mK in the main bedroom. The twelve-hour delayed-driver correction
increases living-room MAE by 4.655 mK.
[Study](successors/nist-room-residual-update-v1/README.md) ·
[Findings](docs/results/2026/11-25/nist-room-residual-update-findings.md) ·
[Verification](docs/results/2026/11-25/nist-room-residual-update-verification.json)

At one hour in the NIST living room, the timely-minus-delayed MAE
contrast worsens by 15.829 mK between test years. The coefficient
card accounts for 7.533 mK and HVAC timing for 7.116 mK. Within
matched months and power regimes, the shift is larger than the
effect of changing their frequency.
[Study](successors/nist-room-timing-attribution-v1/README.md) ·
[Findings](docs/results/2026/11-25/nist-room-timing-attribution-findings.md) ·
[Verification](docs/results/2026/11-25/nist-room-timing-attribution-verification.json)

At one extra hour of room delay, jointly sized temperature bands
cover all 96 targets on 119 of 132 complete February–June Year 2
days. Marginal bands cover five days. The joint bands abstain on
every diagnostic decision at ±0.5 K from the stale observation.
[Study](successors/nist-room-day-bands-v1/README.md) ·
[Findings](docs/results/2026/11-25/nist-room-day-bands-findings.md) ·
[Verification](docs/results/2026/11-25/nist-room-day-bands-verification.json)

In the same NIST house during Year 2, the frozen on-time-driver model raises
one-hour living-room MAE from 0.13562 to 0.14612 K on February–June observations
with one extra hour of room delay. Its bedroom MAE improves from 0.13924 to
0.13857 K. The Year 1 benefit in both rooms fails to repeat.
[Study](successors/nist-room-transfer-v1/README.md) ·
[Findings](docs/results/2026/11-25/nist-room-transfer-findings.md) ·
[Verification](docs/results/2026/11-25/nist-room-transfer-verification.json)

With the latest room average one additional hour late, on-time weather
and HVAC inputs lower one-hour MAE from 0.1674 to 0.1587 K in the living
room and from 0.1638 to 0.1518 K in the bedroom. Refitting with all inputs
delayed gives higher one-hour MAE than the frozen nominal fit.
[Study](successors/nist-room-latency-v1/README.md) ·
[Findings](docs/results/2026/11-25/nist-room-latency-findings.md) ·
[Verification](docs/results/2026/11-25/nist-room-latency-verification.json)

Recent same-clock inputs reduce twelve-hour room MAE from 0.682
to 0.395 K in the living room and from 0.454 to 0.331 K in the
bedroom. Persistence gives 0.373 and 0.320 K on the same windows.
[Study](successors/nist-room-forcing-v1/README.md) ·
[Findings](docs/results/2026/11-25/nist-room-forcing-findings.md) ·
[Verification](docs/results/2026/11-25/nist-room-forcing-verification.json)

On 4,218 matched twelve-hour windows per room, iterating the one-hour
HVAC model with frozen origin inputs raises MAE to 0.682 K in the
living room and 0.454 K in the bedroom. Directly fitting the twelve-hour
increment lowers these to 0.377 and 0.319 K, near persistence.
[Study](successors/nist-room-horizon-v1/README.md) ·
[Findings](docs/results/2026/11-25/nist-room-horizon-findings.md) ·
[Verification](docs/results/2026/11-25/nist-room-horizon-verification.json)

Adding origin heat-pump power and supply-minus-return temperature
lowers one-hour MAE from 0.1106 to 0.1074 K in the living room and
from 0.1147 to 0.1119 K in the bedroom on 4,302 later pairs per room.
Both improve from low to high power. Bedroom error rises from high
to low power.
[Study](successors/nist-hvac-forecast-v1/README.md) ·
[Findings](docs/results/2026/11-25/nist-hvac-forecast-findings.md) ·
[Verification](docs/results/2026/11-25/nist-hvac-forecast-verification.json)

The [NIST room-temperature study](successors/nist-room-drift-v1.0.1/README.md)
joins Year 1 environment and HVAC measurements. On 1,500 later
low-power pairs per room, the gradient model lowers mean error
from 0.1215 to 0.1084 K in the living room and from 0.1165 to
0.1089 K in the bedroom. Living-room error rises in June.
[Findings](docs/results/2026/11-25/nist-room-drift-findings.md) ·
[Verification](docs/results/2026/11-25/nist-room-drift-verification.json)

The [single-jump successor](successors/capacity-jump-v1/README.md)
resolves the remaining 1 mK decision with a first-cycle comfort
violation. With ±1 W net-heat error, the common maximum mismatch
across the 171 variable-capacity boxes lies in 0.162077–0.271982 mK.
[Findings](docs/results/2026/11-25/capacity-jump-findings.md) ·
[Verification](docs/results/2026/11-25/capacity-jump-verification.json)

The earlier [capacity-exchange study](successors/capacity-exchange-v1/README.md)
accounts for sensible heat carried by changes in capacity. With ±1 W of
net-heat error, all 64 boxes allowing both parameters to vary tolerate a
0.5 K inlet offset. Its original analysis certified 170 of the 171
variable-capacity boxes at 0.001 K.
[Findings](docs/results/2026/11-25/capacity-exchange-findings.md) ·
[Verification](docs/results/2026/11-25/capacity-exchange-verification.json)

The [joint disturbance successor](successors/joint-thermal-disturbance-v1/README.md)
encloses the maximum net-heat error for all 301 comfortable parameter boxes.
Every box tolerates ±1 W under its admitted time-varying parameters.
The common limit is between 1.04589 and 1.05410 W after the targeted
refinement. [Findings](docs/results/2026/11-25/joint-thermal-disturbance-findings.md) ·
[Verification](docs/results/2026/11-25/joint-thermal-disturbance-verification.json)

The [variable-parameter successor](successors/varying-parameters-v1/README.md)
extends all 5,832 constant-box verdicts to measurable conductance
histories and capacitance histories with a bounded rate of decrease.
Among 301 certified boxes, 64 allow both parameters to vary. Two
authored failures cover step and continuous capacity histories outside
the bound. [Findings](docs/results/2026/11-24/varying-parameters-findings.md)

The [critical-corner successor](successors/corner-comfort-v1/README.md) now
resolves all 90 old open constant-C/H box roles: 83 whole-box certificates
and seven legal-member refutations. Its
[findings](docs/results/2026/11-24/corner-comfort-findings.md) retain all
5,832 roles, with 301 certificates and 5,531 refutations. An exact positive-
filter/comparison theorem reduces the continuum to two minimum-C extreme-H
plants under the checked cold-outdoor condition. All 22 admitted cases certify
capacity-only +/-10%; 20 certify joint +/-1% C/H. Both runtime replays and
independent continuous certificate checks pass. The
[owner receipt](SOURCES.md#corner-comfort-verification)
records preservation. Physical parameter calibration, actual maximal radii,
time-varying capacity and equipment qualification remain open.

The [constant parameter-box successor](successors/parameter-box-v1/README.md)
extends all-future comfort to unknown constant C/H within closed boxes.
Its [findings](docs/results/2026/11-22/parameter-box-findings.md) retain all
5,832 roles: 218 certificates, 88 strict mean refutations, 90 unresolveds
and 5,436 projections of the 302 original nominal failures. Every admitted
case certifies a joint +/-0.1% box; 20 certify conductance-only +/-1%.
Both complete runtime replays and separate reconstructions pass. These are
authored sufficient regions, with physical calibration, actual maximal
tolerances and equipment qualification still open.

The [net-heat disturbance successor](successors/heat-disturbance-v1/README.md)
now encloses the maximal all-future arbitrary-input radius in all 22 nominally
admitted roles to the 0.1 W numerical target. Its
[findings](docs/results/2026/11-22/heat-disturbance-findings.md) retain all 324
cases and 1,296 budget roles: each admitted role tolerates 1 W/10 W arbitrary
net heat and has a constant-disturbance refutation at 100 W. Their common
maximal budget lies in [36.948201,37.028900] W; four finite-time supports are
strictly tighter than periodic-only margins. Both full runtime replays and
independent continuous-cover audits pass. The 302 old zero-input violations
remain. This extends the input class without retuning nominal tapes or plant
coefficients; physical error calibration, electrical saving and native offers
remain open.

The [repeated-horizon successor](successors/repeated-horizon-v1/README.md)
extends all 22 old 48-hour comfort certificates to every future time under
exact repetition of the unchanged finite heat tape and 24-hour weather.
Its [findings](docs/results/2026/11-21/repeated-horizon-findings.md) retain all
302 original first-horizon violations. Nineteen of 27 tapes preserve minimum
commanded dwell; eight fail at a short final off segment. All 22 all-time
comfort certificates also pass dwell. Both complete runtime replays and
independent audits pass. The scalar RC theorem requires the same repeating
forcing and fixed parameters; physical warm-up, drift robustness, electrical
savings and native/downstream admission remain open.

The [terminal-inventory successor](successors/terminal-inventory-v1/README.md)
accounts for all324unchanged48h finite-start roles. Its
[findings](docs/results/2026/11-21/terminal-inventory-findings.md) retain120
terminal supports excluding zero and204spanning it. The exact phase-correlated
closing family meets continuous comfort in72roles;14also support every required
initial state inside the declared bands. Parent22comfort certificates and302
violations remain unchanged. Symbolic closure supplies no phase sensing,
physical initialization,electrical saving,repeated-control/dwell validity or
native/downstream admission.

The [NIST minute/hour reconciliation](successors/nist-minute-parity-v1/reader-v1.0.2/README.md)
now retains 913 partial-source minute rows and compares six hourly rows under
all 720 registered time/coordinate/encoding roles. Its
[findings](docs/results/2026/11-21/nist-minute-parity-findings.md) show that all
48 nonmissing target cells are compatible with start-label identity means;
12 absences remain. Two failed reader versions are preserved. Nonzero source
seconds,cadence changes and auxiliary columns stay literal. This is prefix
reconciliation; physical units,clock calibration,full-year validity,useful
heat/COP and native/downstream admission remain on HOLD.

The [NIST source-body intake](successors/nist-source-body-v1/navigation.md)
now preserves the original PDF and both hourly HVAC files. Its
[findings](docs/results/2026/11-21/nist-source-body-findings.md) retain all
175,210 hourly slots and confirm both printed November values. Year2
body/index hash disagreements and two literal sub-zero-kelvin readings keep
empirical identification on HOLD. All20 metadata/dictionary unit labels agree;
the accepted review1.0.2 retracts a partial-reading assumption in the retained
candidate report. No native calibration or physical validation is supplied.

The [reported boundary/proration successor](successors/nist-boundary-parity-v1/README.md)
adds143 selected Table3 tokens to the168 immutable Table6 tokens. Its
[findings](docs/results/2026/11-20/nist-boundary-parity-findings.md) retain all96
cross-table comparisons:95 overlap the declared representation boxes and one
November heating pair remains disjoint by1.7kWh nominally. Selected electrical
groups change the printed-annual descriptive decrease from27.5553% to20.1296%
when whole-house dehumidifier electricity is included. Independent accounting
and four exact phase replays pass. Original publication/hourly bytes,visual/
human source review,causal savings and native calibration remain unverified.

The separate [reported heat-pump benchmark](successors/reported-heatpump-v1/README.md)
reconstructs168 printed literature cells into48 monthly mode cards. Its
[findings](docs/results/2026/11-19/nist-hvac-findings.md) distinguish pooled energy
ratios from monthly means, retain16 undefined zero-input cases and expose
asymmetric resistance-energy subtraction. Independent integer reconstruction
and four exact phase replays pass. The captures share one assessor; original
publisher bytes and hourly data were not acquired. Source/rights review,
physical validation and native calibration remain open. The historical pilot
source-hash refusal is retained alongside the passing native main checks.

The [finite-start successor](successors/finite-start-v1/README.md) now begins
from actual declared temperature bands with heating on at zero. Its
[findings](docs/results/2026/11-19/finite-start-findings.md) retain all 324
combinations: 22 continuous 48-hour comfort certificates and 302 strict point
violations. At exact 20°C initialization without outdoor oscillation, five
cycles pass versus 14 under the parent's steady-state assumption. Independent
rational covers and four exact phase replays qualify this authored finite
scenario; physical warm-up, electrical savings and terminal matching remain open.

The [weather-phase successor](successors/weather-phase-v1/README.md) quantifies
continuous comfort under an authored daily outdoor sinusoid of unknown phase.
Its [findings](docs/results/2026/11-19/weather-phase-findings.md) retain all 108
cases: 14 dwell pairs pass at zero amplitude, 11 at ±1 K and none at ±3 K.
All 14 unchanged near-limit source witnesses lack a 1 K robustness margin.
The sharp phase bound assumes a bounded steady RC response; finite initialization,
varying COP, equipment validation and downstream admission remain open.

The [compressor-cycle study](successors/compressor-cycle-v1/README.md) adds
minimum on/off durations and explicit authored startup energy to a matched
constant-forcing periodic comparison. Its
[findings](docs/results/2026/11-19/compressor-cycle-findings.md) retain14feasible
and13excluded dwell cases,plus all108startup slots. Forty-eight cycle witnesses
pass a mean-power cap while exceeding it instantaneously. Exact period and
energy certificates do not establish real cycling performance,annual savings
or downstream offer admission;measured startup/dwell behavior remains open.

The [continuous comfort successor](successors/continuous-comfort-v1.0.1/README.md)
now integrates occupied discomfort along the original main-v2 held commands,
carrying temperature continuously across hours. Its
[findings](docs/results/2026/11-18/continuous-comfort-findings.md)
retain864 building rows and432 explicit process exclusions. Endpoint rectangles
overstate discomfort in204 building rows;660 agree within the numeric guard.
No comfort-screen classification or original system status changes. A separate
analytic crossing implementation passes172800 numeric comparisons. The first
version's rounded diagnostic-interval defect is preserved with its correction;
no physical comfort, equipment efficiency or new holdout is established.

The additive [thermal response exchange](successors/thermal-response-exchange-v1/README.md)
now carries this original plant into independently checked EN-05 offers and
EN-03 site dispatch. Its modeled event relief has positive rebound; the valid
site pairs import more electricity over 48 hours. Equipment validation remains open.

The subsequent [finite transition graph](successors/thermal-transition-graph-v1/README.md)
retains all 7,056 hourly state-pair attempts, including 1,660 refusals, for
independent EN-05 admission and joint EN-03 thermal/battery dispatch. Its
[dated verification](docs/results/2026/11-17/thermal-transition-graph-v1-verification.json)
records the first graph and replay. Fixed 20°C service, invented equipment maps,
known forcing and a seven-state thermal lattice bound this model; a graph
refusal alone does not establish physical impossibility.

The additive [causal zone-inertia study](successors/causal-zone-envelope-v1/README.md)
now retains continuous temperature and bounded future disturbances. Its
[first findings](docs/results/2026/11-17/causal-zone-envelope-v1-findings.md)
certify six minimum event-cap cases and all 48 finite policy executions under
a 19.5–20.5°C band, disabled dedicated store and 44/48-hour recovery obligations.
These invented-model results do not replace the fixed-temperature graph or
establish real equipment efficiency. Subsequent stateful EN05 admission is
documented in the workspace registry; whole-site stateful use remains open.

Current delivery and proof limits are recorded in
[release status](docs/release-status.json).
Development delivery is integrated in
[PR #1](https://github.com/alvarovillalbaa/thermal-efficiency/pull/1).

```sh
PYTHONPATH=src python3.12 -m thermal_efficiency demo
PYTHONPATH=src python3.12 -m unittest discover -s tests/unit
```

The SDK compares heat recovery and thermal storage with rule-based and predictive
control while retaining electrical auxiliaries, backup, stored energy, service
failures and signed environmental exchange. Its public interfaces are
`simulate(plant, scenario, controller)`, `fit_surrogate(calibration_data, protocol)`
and `export_flexibility(state, horizon)`.

The [thesis](reports/thesis.md), [acceptance map](docs/references/acceptance.md),
[model cards](reports/model-cards.md) and [commands](docs/references/commands.md)
describe the 1296-run synthetic study and its limits. Run
`PYTHONPATH=src python3.12 scripts/study.py main --replay` to reproduce its complete
ledger. All first outcomes and protocol deviations are retained. The fitted
surrogate fails dynamic holdout tolerance and is explicitly rejected for control.

New surrogate work can use the separate [chronological evaluator v2](successors/chronological-surrogate-v2/README.md).
It rejects undeclared groups, duplicate/reordered intervals, inconsistent
durations and discontinuous states before computing errors. Its exploratory
reassessment preserves the original failed tolerance and every frozen v1 artifact.

Start with the [source spec](docs/provenance/EN-04-thermal-efficiency.md) and
[physical boundary](docs/references/model.md). All bundled maps, buildings and
process loads are hypothetical. Synthetic calibration, forecast and robustness
results cannot establish real equipment efficiency, climate transfer, process
product quality or operating safety. No code redistribution license is assigned.

[References](REFERENCES.md) · [Sources](SOURCES.md) · [Evidence limits](GAPS.md)
