# A conditional source-minute/hour reconciliation

Date: 2026-11-21.

This study tests only the first three hourly HVAC records in each retained
NIST year. It reuses the [accepted intake review](../nist-source-body-v1/review-correction-v1.0.2/README.md)
and its empirical HOLD. Neither data repair nor a calibrated thermal model
follows from numerical compatibility in this small exposed prefix.

## Source versions and partial-byte admission

The [NIST data page](https://pages.nist.gov/netzero/data.html) links minute
readings, hourly aggregates, metadata and issue logs. Its FAQ describes
different aggregation methods by channel and warns about missing reset
minutes and unfiltered sensor faults. Source bytes and those warnings do not
identify physical clock or unit truth.

The public GitHub repository has master/dev and nist-pages branches. The
[published hash update](https://github.com/usnistgov/netzero/commit/9dfcc87bdeddd4f28b621f001e191aa95522d5fb)
dates to 2018-09-18. The connector-observed nist-pages tree carries the exact
current website index blob; master carries the older index already pinned by
the intake. Recompute Git SHA1 over `blob SIZE\0BODY`, SHA256 and byte identity
against both old local bodies. These are byte/version relationships rather
than signed author authentication or a mapping to missing historical S3 bodies.

Four Python-subprocess curl calls failed DNS before any HTTP response. Their
original protocol and receipt remain. A separately registered direct
exec_command curl transport succeeded after a HEAD check. Each direct request
has one GET, no redirects/retries and distinct output paths. Two minute ranges
must return206, Content-Range0-65535/TOTAL and exactly65,536bytes. Two full
minute metadata responses must return200 and fit their fixed caps. The exact
bodies and selected headers remain; HTTP wire bytes are not preserved.

A range digest is a prefix digest, never a full-object integrity check. The
final incomplete CSV line is retained in the raw body and excluded from row
parsing, with its byte count/hash recorded. Every complete prefix row, source
timestamp and numeric/missing lexeme enters a canonical stream hash. No later
minute records are inferred or downloaded.

## Time, missingness and coordinate alternatives

Each target hourly timestamp h has two explicit interpretations: [h,h+1h)
for a start label and (h-1h,h] for an end label. A window preceding the declared
dataset origin or extending beyond the last complete captured minute is
unavailable. Present minute timestamps and absent expected one-minute ticks
are counted separately. Empty and NA cells remain missing; only available
numeric cells contribute to their channel's mean. Missing hourly values remain
missing even if minute values exist.

Literal minute offsets are used when present. A naive minute timestamp is
assigned the paired hourly-origin offset solely as a conditional prefix-local
clock hypothesis. The selected dates do not cross a daylight-saving change.
This supplies no authenticated sensor clock or whole-year labeling convention.

For the four named heat-pump dry-bulb/dewpoint channels, retain all three affine
maps a*x+b: identity; (9/5)*x+32; and (5/9)*x-160/9. Every other channel stays
at identity, including the dehumidifier channels already labeled Fahrenheit.
Minute/hour metadata labels are rejoined independently. Agreement of labels
does not identify physical units, and repeated unaffected-channel roles are
controls rather than independent temperature evidence. No map is adopted to
repair data or fit equipment.

## Numerical models and exact residuals

For n available numeric minute lexemes v_i, define mu=sum(v_i)/n and
delta=h-(a*mu+b), using exact decimal-rational values. The first numerical
model assumes normal, finite binary64 conversion, summation, division, affine
evaluation and round-trip decimal output. With eps=2^-53, m=n+8 and
gamma=m*eps/(1-m*eps), retain the conservative computational envelope

```
B = gamma * (abs(a)*sum(abs(v_i))/n + abs(b) + abs(h)).
```

The usual product bound on up to m factors(1+error), with each relative
rounding error bounded by eps, gives gamma; absolute input sums retain
cancellation sensitivity. The extra operations cover division, affine
coefficient/evaluation and output representation. This is an explicitly
conditional arithmetic model, not evidence of the publisher's implementation.
The input reader restricts the numerical scale to exclude overflow and
underflow concerns for these decimal data.

The second authored encoding model adds (abs(a)+1)/20,000. It permits at most
0.00005 encoding error per minute input and in the hourly output; averaging
does not multiply the per-input error by n. This is a registered numerical
representation sensitivity, not inferred printed precision or calibrated
measurement uncertainty. Neither envelope is fitted after results.

Only |delta|<=B is COMPATIBLE_UNDER_HYPOTHESIS. Otherwise the role is
INCOMPATIBLE_UNDER_HYPOTHESIS. Hourly missingness, unavailable windows and no
numeric minutes have separate noncomparative statuses. A compatible role does
not validate physical units, clock alignment, the data-acquisition system or
the algorithm used for the full year.

Primary Fraction parsing/datetime/window selection are checked by Decimal
integer ratios, explicit calendar UTC conversion, a separate CSV lexer,
integer common-denominator sums and expected-tick lookup. They share raw
source IO, the registered hypotheses and exact rational arithmetic. This is
not an independent physical observation or formal proof assistant.

The earlier two literal negative-kelvin readings, digest disagreement, November
table discrepancy and absent useful-heat/validity/calibration evidence remain.
No physical cause of invalid readings, full minute-object authentication,
whole-year aggregation, energy/COP, model calibration, native/downstream
admission, hardware or operating authority is supplied. Future recovered
laptop work remains a separate source reconciliation.
