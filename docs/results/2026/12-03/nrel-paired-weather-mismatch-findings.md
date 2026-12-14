# Auxiliary-runtime rankings under different site weather mixes

With the pooled six-bin temperature mix held fixed, **13 of 55** NREL
site pairs can reverse their equal-bin auxiliary-runtime ordering under
all allowed rounding at a displacement budget of **2 °F per site**.
Requiring both sites to retain the same 20 °F mean still leaves **five**
pairs that can reverse throughout rounding, plus one that can reverse
at some rounded values. The reported radius measures average absolute
displacement of heating-time weight from each site's equal-bin baseline.
The transport distance between the two site mixtures is twice that radius.
[NREL Table 12 and field report](https://research-hub.nlr.gov/en/publications/field-validation-of-air-source-heat-pumps-for-cold-climates/)

| Displacement budget per site | Same changed mix at both sites, robust reversals | Different mixes with fixed pool, possible / robust | Different mixes with fixed pool and equal means, possible / robust |
|---:|---:|---:|---:|
| 0 °F | 0 | 0 / 0 | 0 / 0 |
| 0.5 °F | 3 | 4 / 4 | 1 / 1 |
| 1 °F | 4 | 7 / 7 | 3 / 1 |
| 2 °F | 7 | 13 / 13 | 6 / 5 |
| 4 °F | 12 | 16 / 16 | 8 / 6 |
| 8 °F | 13 | 18 / 18 | 8 / 6 |

For **Sites 4 and 6**, take the site with higher runtime at equal weights,
Site 4. Move one thirty-first of its heating-time weight from 8–12 °F
to 12–16 °F and the same amount from 24–28 °F to 20–24 °F. Move the
weights in the reverse directions for Site 6. Both means stay at 20 °F.
The two moves cost **8/31 °F per site** and reach the adverse rounding
tie. Slightly more weight on the same moves yields a reversal throughout
rounding. The shift redistributes time around the same mean temperature.
[Exact tie paths](../../../../successors/nrel-paired-weather-mismatch-v1/results/study.json) ·
[Shared weather comparison](nrel-auxiliary-weather-radius-findings.md)

The independent audit rebuilt both display-rounding models from the
second Table 12 transcription. It certified 50 attaining ties and 170
unreachable endpoints through 109,122 support checks. It also checked
the equal-mean constraints using a separate supporting-price argument
in each sign region. Both the exact replay and the audit passed in a
read-only Gitless stage, and both rejected an altered study hash. The
22 native unit tests and the original EN-04 verification passed.

These are modeled redistributions of heating-time weight between the
published bin centres. They apply to reported auxiliary runtime outside defrost.
Actual site weather differences, matched electricity use and causal
equipment effects require separate evidence.

[Frozen method](../../../../successors/nrel-paired-weather-mismatch-v1/README.md) ·
[Verification](nrel-paired-weather-mismatch-verification.json)

From the `thermal-efficiency` repository root, replay and audit the result.

```sh
python3.12 -B successors/nrel-paired-weather-mismatch-v1/verify_export.py \
  --freeze-sha256 76e4cc221bbafbff8c4e7b2c666fe7e49021ec0f5610446746f548008f8617cf \
  --study-sha256 00ed50aaef730af1c3d32cdd63dc87be4cb4b869823a1e41f9fd1cc97ce26cf6 \
  --replay-python "$(command -v python3.11)" --audit-python "$(command -v python3.12)"
```
