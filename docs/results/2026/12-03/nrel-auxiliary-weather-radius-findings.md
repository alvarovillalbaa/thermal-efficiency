# Sensitivity of auxiliary-runtime comparisons to the weather mix

Starting from equal heating-time weights across the six matched
bins, **three of 55** all-electric site comparisons can reverse
under every permitted rounding after an average absolute shift
of just **0.5 °F** in bin-centre weight. With a 2 °F shift budget,
seven pairs can reverse and 48 retain the original strict order.
[NREL field report](https://research-hub.nlr.gov/en/publications/field-validation-of-air-source-heat-pumps-for-cold-climates/) ·
[Equal-bin reference](../12-02/nrel-auxiliary-weather-findings.md)

| Average displacement budget | Original order guaranteed | Reversal possible at some rounding | A reversal holds through all rounding |
|---|---:|---:|---:|
| 0 °F | 55 | 0 | 0 |
| 0.5 °F | 52 | 3 | 3 |
| 1 °F | 51 | 4 | 4 |
| 2 °F | 48 | 7 | 7 |
| 4 °F | 42 | 13 | 12 |
| 8 °F | 40 | 15 | 13 |

At 0.5 °F the three reversible pairs are **Sites 4 and 6**,
**Sites 5 and 11** and **Sites 8 and 12**. An example for Sites
4 and 6 moves one ninth of the total heating-time weight from
8–12 °F into 12–16 °F. The centers are 4 °F apart, so the
change costs **4/9 °F** and brings the adverse rounding endpoint
to a tie. Slightly more weight on the same move reverses the
order throughout the allowed rounding. For Sites 2 and 11,
the corresponding tie distance is **3.36434 °F**, roughly
7.6 times as large. Both pairs reverse relative to their
site-specific comparisons at equal bin weights, with different
sensitivity to the choice of common weather weights.
[Exact distances and transport witnesses](../../../../successors/nrel-auxiliary-weather-radius-v1/results/study.json)

The audit rebuilt the contrasts from the DOE transcription,
checked 29 attaining transport plans and matching lower-bound
certificates, and verified 81 unreachable tie endpoints. Python
3.11 reproduced the result and Python 3.12 verified the audit
in a read-only Gitless stage with network access denied. Both
processes rejected altered pins.
[Verification](nrel-auxiliary-weather-radius-verification.json)

The distance concerns a reallocation of heating-time weights
between published outdoor-temperature bins. The table measures
auxiliary runtime outside defrost. The public catalogue lists
hourly files, which remained inaccessible to the available
retrieval methods. Electricity use at matched weather and
whole-winter representativeness therefore remain open.
[DOE hourly data catalogue](https://heatpumpdata.energy.gov/data/studies/nrel-field-validation-air-source-heat-pumps-cold-climates-2021-2023)

## Reproduce the verification

```sh
python3.12 -B tools/verify_nrel_weather_radius_export.py \
  --freeze-sha256 82410500b61ed2934776418672fbd1f803e5e4fa63367a7c61f0698539205354 \
  --study-sha256 5b618ec3a9afa2b4c07b9f2367b7359bb2a7aae7b6f14e43552010770cf6814f \
  --replay-python python3.11 --audit-python python3.12
```
