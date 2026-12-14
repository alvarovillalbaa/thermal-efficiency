# Source and accounting boundaries

Primary source: Fanney et al., *Small Changes Yield Large Results at NIST's
Net-Zero Energy Residential Test Facility*, DOI
[10.1115/1.4037815](https://doi.org/10.1115/1.4037815). Table6 and footnotes were
read in [PMC](https://pmc.ncbi.nlm.nih.gov/articles/PMC5865221/) and the extracted
text on printed page20 of the [NIST PDF](https://tsapps.nist.gov/publication/get_pdf.cfm?pub_id=921737).
No claim of visual screenshot review or preserved original publication bytes.

Table6 uses July–June columns for both periods; Year2 actually covers
February2015–January2016. Y1August, Y2October and Y2January have reported missing
dates. Subsystem energy values are not prorated for these gaps. All12 reported
months stay in each sum. The gap tags give reported dates without inferring an
hour count, filling records or changing the denominator. The source is one house,
not24 independent experimental specimens.

For mode `m`, pooled ratio is `sum(Q_m)/sum(E_m)`, equal to the electricity-weighted
mean of defined monthly `Q_m/E_m`. The unweighted positive-input mean answers a
different descriptive question. An additional positive-output filter excludes
Y2May heating despite its2.4kWh input; that selection must be explicit. Source
zero COP entries in0/0 months are placeholders, not observed zero efficiency.
Unweighted averaging of all12 source COP entries is retained only as a naive
comparator. Dehumidification COP is a daily-ratio average in the paper and is
excluded; retained cells cannot reconstruct it.

Heating thermal load includes resistance heat and heating input includes its
electrical consumption. Removing only `R` from input gives `Q/(E-R)` with an
inconsistent service boundary. Under the explicitly conditional unity
electrical-to-heat assumption, subtracting it from both sides gives
`(Q-R)/(E-R)`. This is accounting, not a compressor-only efficiency estimate:
fans, auxiliary loads, heat delivery and control interactions are not isolated.
Zero remaining input stays undefined. Neither subtraction simulates removing
the heater. Weather, ventilation, thermostat, heater rating and dehumidification
configuration changed between periods; the comparison is not a causal savings
study. Year2's separate dehumidifier is not fully represented in these heat-pump
mode denominators, so a whole-HVAC or whole-building claim is unsupported.

Independent nonnegative closed half-last-digit boxes reflect possible printing
representations only:0.05kWh for energy and0.005 for COP. They assume independent
cells and do not bound measurement error, missing energy, covariance or physical
uncertainty. The auditor uses a separate CSV parser and scaled integers, sharing
the source assessor, written equations and exact rational arithmetic. Replays
and mutation refusals verify this accounting implementation, not the experiment.

The native hypothetical EN04 studies remain immutable and separate. No new
measurements, equipment qualification, climate transfer or operating authority.
