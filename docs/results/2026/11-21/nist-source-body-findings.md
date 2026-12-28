# Preserved NIST bodies expose an empirical admission hold

The [source bundle](../../../../successors/nist-source-body-v1/navigation.md)
now contains ten exact HTTPS response bodies (4,559,069 bytes) and the exact
8,289-byte Git-pinned hash index. It includes the 30-page article, two hourly
HVAC files, their metadata, the data dictionary, two issue logs and current
website/index bodies. These are previously published observations from one
laboratory facility with virtual occupancy; no new measurement was made.
All ten urllib DNS failures remain; ten separate curl GETs succeeded without
redirects or retries. Existing Poppler was reused without an installation.

The [accepted review 1.0.2](../../../../successors/nist-source-body-v1/review-correction-v1.0.2/review.json)
is canonical for interpretation. Empirical identification remains **HOLD**.
Acquiring source bytes is useful progress, with no admission to the native
thermal model or downstream EN05/EN03 consumers.

| Source check | Observed result |
| --- | --- |
| Year1 HVAC, metadata; dictionary; both issue logs | All five match the current website index and S3 SHA256/MD5 |
| Year2 HVAC and metadata | Both disagree with the current index and advertised S3 SHA256/MD5; response ETag MD5 matches each downloaded body |
| Current versus pinned index | 47 versus 46 entries; preserve both versions |
| Metadata/dictionary HVAC unit labels | All 20 agree |
| Literal temperature admission | Two cells imply negative kelvin under the documented degrees F labels |
| Negative power values | 247 retained readings: 243 indoor-unit and four dehumidifier values |

The [complete inventory](../../../../successors/nist-source-body-v1/text-correction-v1.0.1/results/inventory.json)
retains **17,521 timestamped rows and 175,210 numeric slots**: 138,674 numeric
values and 36,536 empty cells. Year1 has 8,761 rows, ending at July1,2014 00:00;
Year2 has 8,760, ending at January31,2016 23:00. Both have unique UTC instants
and one-hour UTC steps. These facts do not establish start/end labeling or full
valid-minute coverage. The extra Year1 endpoint is preserved, not dropped.
All four Year1 whole-house dehumidifier channels contain 8,761 absences each;
absence is never converted to measured zero. Missingness, extrema, signs and
monthly known-cell counts are retained for every channel. Every literal cell,
including its source row and timestamp, enters a regenerated stream hash.

The two sub-zero-kelvin witnesses occur at source row2217, timestamp
2015-05-04 10:00:00-04:00: dehumidifier inlet -210329530.77464998 and outlet
-228292926.93213338, both labeled degrees F. Exact scale/offset arithmetic
rejects their literal physical-temperature interpretation. It does not identify
whether an encoding, sentinel, sensor fault or later preprocessing caused them.
No reading is repaired, filtered or clipped. Negative power remains a separate
uninterpreted data-quality finding; it is not assigned a physical cause.

The original PDF is SHA256
d496fafdf6158da6c7004af66e27921c61c7d614ca83f9b30198af0c9ff20cae.
Local text extraction agrees with all **143 selected Table3 and168 selected
Table6 tokens** in the old frozen transcriptions. The same assessor inspected
both complete rendered table pages. Table3 really prints November Y1 heating
830.4kWh; Table6 really prints832.1kWh. Thus the missing local-body/visual check
is resolved for those pages, while the discrepancy itself remains unexplained.
The source's dated gap footnotes and reversed missing-day prose are retained.
Neither the rendered pages nor the shared Poppler channel supply an independent
human source review. All older table accounting and representation-box results
remain unchanged.

Two corrections are explicit. The [first attempt](nist-source-body-first-failure.json)
stopped because the PDF parser omitted the (-) annotation in COP row labels;
the subsequent auditor had no result file to read. [Reader1.0.1](../../../../successors/nist-source-body-v1/text-correction-v1.0.1/README.md)
fixes only that label extraction. Separately, a partial metadata reading led
to an unsupported unit-conflict claim in the first source review and candidate
hold reason. The complete inventory's own 20 cards contradict that prose.
[Review1.0.2](../../../../successors/nist-source-body-v1/review-correction-v1.0.2/README.md)
retracts it and independently rejoins all20 labels. The frozen parent prose,
candidate report and auditor remain unchanged as superseded evidence. Their
numeric PASS did not validate the erroneous prose semantically. The accepted
review uses the supported digest, literal-temperature and coverage/boundary
holds instead. Reused source cases are not new independent confirmation.

The [separate Decimal auditor](../../../../successors/nist-source-body-v1/text-correction-v1.0.1/results/audit.json)
reconstructs all175,210 hourly slots using a different parser and integer-ratio
canonicalization. Seven intake controls and three PDF-label regression controls
pass per runtime. Six inventory/audit/review replays agree on Python3.11/3.12.
Twelve inventory corruptions, four accepted-review corruptions and12 FND
hash/producer/unit corruptions are refused. Four derived FND envelopes carry
the source freeze, inventory, numeric audit and accepted review; they grant no
rights or empirical admission. Native checks retain22 tests per runtime,
1,296 main runs/31,104 independently accounted intervals, 862 feasible/434
infeasible outcomes,26 FND envelopes and the historical pilot source-hash refusal.
The failed surrogate and superseded main-v1 remain preserved.

The selected HVAC columns lack heat-pump air mass flow/useful-heat output,
per-hour valid-minute counts and calibration/quality records. No energy, COP,
causal saving, equipment identification or consumer model is estimated. Next:
resolve the Year2 body/index versions and literal invalid readings, support
sensor/aggregation semantics, then obtain compatible heat/output and service
metadata before registering identification and a chronological holdout.

The [owner receipt](nist-source-body-verification.json) and
[workspace receipt](../../../../../docs/results/2026/11-21/nist-source-body-verification.json)
record preservation and verification. Storage Guard found9.4GiB free against
34.0GiB required. This bounded intake creates no environment or source-tree
copy; fresh source export/install remain gated. No publication, rights grant,
hardware action, operating authority or recovered-laptop merge occurred.
The complete research portfolio goal remains active.
