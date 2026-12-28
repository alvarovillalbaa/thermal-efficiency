# Auxiliary heat comparisons at the same outdoor-temperature mix

Two of **55 all-electric site comparisons** reverse when six
outdoor-temperature bins from 8 to 32 °F receive equal weight.
Using each site's own heating-time mix, Sites 2 and 4 spend a
smaller share of heating time on auxiliary operation than Sites
11 and 6, respectively. Under equal bin weights, both comparisons
reverse. The signs remain strict within the table's display
precision and under either interpretation of auxiliary-hour rounding.
[NREL Table 12](https://www.nrel.gov/docs/fy23osti/84745.pdf#page=69) ·
[DOE table rendering](https://heatpumpdata.energy.gov/system/files/files/cchp-2024-09/Winkler%20Ramaraj%20-%202023%20-%20Field%20Validation%20of%20Air-Source%20Heat%20Pumps%20for%20Cold%20Climates.pdf#page=69)

| Site pair, first minus second | Site-specific heating-time mix (percentage points) | Equal common-bin mix (percentage points) |
|---|---:|---:|
| Site 2 minus Site 11 | −0.761 to −0.388 | +4.366 to +4.567 |
| Site 4 minus Site 6 | −1.109 to −0.836 | +0.200 to +0.400 |

Intervals are rounded outward for display. Across arbitrary shared
weights over these six bins, **40 pairs** keep the same strict
order. For **13 pairs**, choosing one bin or another gives strictly
opposite orders even with rounding. The remaining two pairwise
bounds can include equality or depend on rounding for their sign.
Sites 8 and 12 remain the two highest under the equal-bin mixture.
Site 3 is retained as a separate gas-backup comparison.

The site-specific ratios use the original auxiliary runtime, its
printed share of heating time and the table's available hours.
The exact bounds allow simultaneous compressor and auxiliary
operation in the reported heating denominator. The calculation
retains all 108 table cells, with numeric zero-percent bins
kept distinct from missing percentages.

The audited result uses Table 12 as a standalone summary because
its caption and §5.4 give different winters. The DOE hourly CSV
was inaccessible through the available transports. Auxiliary
runtime in this table excludes defrost. The result gives no net
heat or electrical-energy attribution to defrost and recovery.
[DOE field-data catalogue](https://heatpumpdata.energy.gov/data/studies/nrel-field-validation-air-source-heat-pumps-cold-climates-2021-2023)

The independent audit verified 48 site-ratio bounds, 1,152
supporting vertices and 110 pair comparisons across both rounding
interpretations. The exact replay ran from a read-only,
network-denied Gitless export. All 22 native unit tests passed,
and the native verifier replayed 1,296 scheduled simulations
with 31,104 accounted intervals.

[Frozen method](../../../../successors/nrel-auxiliary-weather-v1/README.md) ·
[Exact results](../../../../successors/nrel-auxiliary-weather-v1/results/study.json) ·
[Verification](nrel-auxiliary-weather-verification.json)

## Reproduce the verification

```sh
python3.12 -B tools/verify_nrel_auxiliary_weather_export.py \
  --freeze-sha256 4fb414fe8a8cf607c22d713e1bd761910ba45335ecae66c456c2955d88bc5f4d \
  --study-sha256 3b5746848ea16302671d5ad4af975a992b752fa246110656782970b4f07a4373 \
  --replay-python python3.11 --audit-python python3.12
```
