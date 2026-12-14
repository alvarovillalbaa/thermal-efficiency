# Measured minute/hour parity supports a bounded source correspondence

Date: 2026-11-21. Owner: EN-04. Empirical identification: **HOLD**.

The first three published hourly HVAC rows per year are numerically compatible
with means of the captured minute records in intervals beginning at each
hourly label, with no temperature-coordinate conversion. All **48 nonmissing
target cells** pass the registered conditional binary64 arithmetic envelope;
the other **12 hourly absences** remain missing. These six hourly rows are
exposed source cases, not independent confirmation or whole-year validation.

| Start-label identity comparison | Compatible | Incompatible | Hourly missing |
| --- | ---: | ---: | ---: |
| July1,2013,first three rows | 18 | 0 | 12 |
| February1,2015,first three rows | 30 | 0 | 0 |
| Total | 48 | 0 | 12 |

The exact largest literal residual is 787/4000000000000000 in Year1 and
69/200000000000000 in Year2, in the respective channels' source units.
These are arithmetic discrepancies, not measurement-error estimates. Each
year's three start-label means use 59,60,60 timestamped records. The first
clock-minute bin contains no record in the retained file prefix; this is not
an authenticated physical acquisition-coverage statement.

Both alternative affine temperature maps fail all24selected dry-bulb/dewpoint
cases under start-label windows, including the looser registered encoding
model. They do not justify converting these hourly values relative to these
minute values. This also does not establish that the physical temperature
unit labels themselves are correct. All20minute/hour metadata unit labels
agree, which is documentary parity rather than metrology.

Under the end-label identity alternative, two first-hour windows are
unavailable because they precede the declared data origins. Of32available
nonmissing comparisons,30fail and two unchanged zero-airflow controls agree.
All16available temperature comparisons fail under that clock alternative.
The result supports start-label arithmetic in this small prefix without
authenticating the sensor clock or extending the convention to the full year.

The full design retains **720 repeated hypothesis roles** over60channel slots:
two clock windows,three affine maps and two numerical models. There are204
compatible and276incompatible calculated roles,144hourly-missing roles and96
unavailable-window roles. These are repeated mathematical alternatives,not
720independent observations or accuracy rates. Missingness never becomes zero.

## Source versions and byte boundaries

The [NIST data page](https://pages.nist.gov/netzero/data.html) describes
channel-specific aggregation and warns about reset gaps and unfiltered
instrument errors. This study retains two exact65,536byte minute ranges and
two full minute metadata bodies: **257,301new response bytes**. Both ranges
returned206with exact Content-Range; metadata returned200. Full minute objects
were not acquired and their hashes were not verified.

The ranges contain502complete Year1 rows and411Year2 rows:7,122numeric and
2,008missing scientific-channel cells. All1,826auxiliary cells in DayOfWeek
and TimeStamp_Count remain literal and uninterpreted. Both incomplete final
CSV fragments remain in the raw bodies with separate counts/hashes.

Every captured timestamp uses an explicit offset and nonzero seconds.
Year1 starts at00:01:14and has499intervals of60s,one of61s and one of62s.
Year2 starts at00:01:50and has407intervals of60s,two of59s and one of61s.
No timestamp is rounded or shifted. Occupied clock-minute bins and source
record counts remain distinct; auxiliary counters are not treated as validity
or service flags.

The [published hash update](https://github.com/usnistgov/netzero/commit/9dfcc87bdeddd4f28b621f001e191aa95522d5fb)
dates to2018-09-18. Connector-observed nist-pages and master trees contain the
exact current47-entry and older46-entry indexes already retained locally.
Both Git blob identities and byte equality are verified. This explains which
branch supplies each index; it does not map the changed2020S3bodies to missing
historical content or resolve the hash disagreements. Public API observations
are not signed author provenance.

## Failures, verification and scope

Four Python-subprocess curl requests failed DNS before HTTP. Their original
protocol and [failure receipt](../../../../successors/nist-minute-parity-v1/source/acquisition.json)
remain. A separately declared direct curl transport acquired the bounded
bodies without redirects or automatic retries.

Two frozen reader attempts then refused inputs before producing any complete
comparison matrix. The [original](nist-minute-parity-first.json) assumed only
ten minute channels; [reader1.0.1](nist-minute-parity-corrected-first.json)
admitted the two auxiliary columns but still assumed zero-second timestamps.
The [canonical reader1.0.2](../../../../successors/nist-minute-parity-v1/reader-v1.0.2/README.md)
preserves all columns and literal whole seconds. Targets,temperature maps,
numerical envelopes and missing policy stay unchanged. Both failed freezes,
their controls and all source bytes remain immutable; no reused case is
relabeled as independent confirmation.

The [study](../../../../successors/nist-minute-parity-v1/reader-v1.0.2/results/study.json)
and [audit](../../../../successors/nist-minute-parity-v1/reader-v1.0.2/results/audit.json)
agree on all720roles and every complete prefix lexeme. The separate audit
uses Decimal integer ratios,calendar UTC conversion,a different CSV lexer,
integer common-denominator sums and independent clock selection. Source IO,
registered hypotheses and exact rational arithmetic are shared. Numerical
agreement is not independent physical validation or a formal proof assistant.

Verification includes29controls/runtime and four exact study/audit replays
on Python3.11/3.12,16whole-report plus four prefix corruptions refused,and
seven derived FND-01 artifacts with21hash/producer/unit refusals. The
[analysis](nist-minute-parity-analysis.json) and five CSVs retain1,689rows and
18,764data cells: [roles](nist-minute-parity-roles.csv),
[windows](nist-minute-parity-windows.csv), [groups](nist-minute-parity-groups.csv),
[units](nist-minute-parity-units.csv), [auxiliary literals](nist-minute-parity-auxiliary.csv).
Six native checks retain22tests/runtime,1,296main rows,31,104independent
Decimal intervals,26FNDrecords and the failed surrogate/pilot boundaries.
The historical pilot source-hash refusal is not retried or retired.

The [owner receipt](nist-minute-parity-verification.json) and
[workspace receipt](../../../../../docs/results/2026/11-21/nist-minute-parity-verification.json)
bind preservation. All175,210earlier hourly slots and their quality findings
remain. The two negative-kelvin literals lie outside this prefix; their cause
is still unknown. The Year2 body/index disagreement,November table discrepancy,
full-year valid-minute coverage,source calibration and useful-heat numerator
remain unresolved. No heat output,COP,energy saving,physical unit correction,
thermal parameter fit or native/downstream admission is supplied.

Next: resolve historical-body/metrology provenance and obtain compatible
thermal-output/service evidence before registering model identification.
No new measurement,environment,installation,source-tree copy,publication,
hardware,operating authority or recovered-laptop merge occurred. Fresh source
export/install remains gated by Storage Guard. The whole portfolio goal is active.
