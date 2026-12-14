# Source review correction 1.0.2

The first partial review incorrectly inferred a dehumidifier unit conflict from
heat-pump metadata rows. The complete inventory actually reports agreement in
all 20 metadata/dictionary HVAC unit labels. Its hardcoded second hold reason
and the earlier source-review prose contradict those computed cards. This
explicit successor retracts that claim and preserves the original sources,
protocol, inventory and auditor outputs unchanged. The old auditor checks
byte/numeric consistency but did not validate that prose claim semantically.

The canonical [accepted review](review.json) independently rejoins every unit
label and retains exact witnesses for literal temperatures below absolute zero
and negative power. SI/Fahrenheit arithmetic diagnoses the declared-unit
interpretation only. It does not reinterpret units, repair a sensor, identify
a sentinel or remove any reading. Empirical identification remains on HOLD
for supported reasons, including the Year2 source-digest disagreement.

Run `python3 -B review.py --check` for an offline readback. The same source
assessor and exposed cases are reused; no independent physical confirmation,
calibration, downstream admission or new measurement is supplied.
