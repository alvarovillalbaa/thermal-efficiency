# Primary source and limits

The [NIST data page](https://pages.nist.gov/netzero/data.html) identifies one
instrumented laboratory house with virtual occupancy and two operating years.
It warns that minute-scale resets, missing data and erroneous zero readings
remain in the data. The selected hourly CSVs do not carry per-channel valid-minute
counts, calibration certificates or heat-pump air mass flow/useful-heat output.
No full-year thermal performance or calibrated plant can be reconstructed from
these selected columns alone.

Ten exact response bodies were captured through direct curl GETs. All ten
earlier urllib DNS failures are retained separately. Raw wire bytes and TLS
certificate transcripts were not preserved. Selected response headers omit
transient cookies and request identifiers. The current website hash index
and [Git-pinned index](https://github.com/usnistgov/netzero/blob/6af467960f12f6ae444125e961522b2a03dca232/data/hashes.csv)
are distinct source versions; the exact Git blob identity is checked locally.
HTTP origin, byte integrity, author authenticity and scientific validity are
separate claims. Neither an ETag nor a matching digest establishes the latter.

The [article body](raw/article.pdf), obtained from the
[NIST publication endpoint](https://tsapps.nist.gov/publication/get_pdf.cfm?pub_id=921737),
is the 30-page author manuscript for DOI 10.1115/1.4037815. Existing Poppler
rendered printed pages 17 and 20. The same assessor visually inspected both
complete pages, their month headings and footnotes. Table 3 prints November Y1
heating as 830.4 kWh; Table 6 prints 832.1 kWh. Both figures are genuinely in
this PDF. This resolves the missing local-body/visual-read boundary for those
pages but leaves the source discrepancy unexplained. The earlier mathematical
representation-box result is unchanged. The full article prose was already
exposed; the two page renders are not independent human source review.

The dictionary's two dehumidifier air-temperature unit labels are degrees F,
while selected metadata declare degrees C. This is a documentary conflict;
the audit neither selects a true unit nor converts raw values. The heat-pump
temperature labels, physical sensor calibration and later source-version edits
also need supported interpretation before identification.

Year2 HVAC and metadata downloads have matching response ETags interpreted as
MD5 diagnostics, but disagree with the advertised S3 SHA256/MD5 and the current
website index. Earlier pinned hashes are retained too. No digest, header or
body is repaired to force agreement. This discrepancy is an admission hold,
with no assertion about its cause or the correct historical version.

The Year2 issues file has an .xls URL/name but an OOXML ZIP signature. It remains
in its downloaded form. No macros or office application are executed. Reading
spreadsheet/Word XML as data is permitted; no embedded code runs.

The site presents the data as openly available. Local research acquisition
grants no independently determined redistribution right; external publication
and independent rights review remain pending. No hardware, operating action,
new measurement, native calibration or recovered-laptop data merge occurs.
