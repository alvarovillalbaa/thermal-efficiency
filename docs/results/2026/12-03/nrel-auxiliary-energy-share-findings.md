# Auxiliary runtime and electricity give different site comparisons

In the NREL winter 2021–2022 summary, comparing how long the
auxiliary heater was on and comparing its share of reported heating
electricity give strictly opposite orders in **12 of 55 all-electric
site pairs**. Three of these reversals survive any allocation of the
reported reverse-cycle electricity between the resistance heater and
the other equipment. Conditional bounds based on rated strip power
leave those same three reversals. [Exact calculation](../../../../successors/nrel-auxiliary-energy-share-v1/results/study.json) ·
[NREL Table 11](https://www.nrel.gov/docs/fy23osti/84745.pdf#page=56)

## Heating and reverse-cycle boundaries

Site 6 shows **1.95–2.05%** auxiliary-on time and Site 10 shows
**2.85–2.95%**. The heating-only resistance electricity shares are
**17.53–17.55%** and **8.78–8.81%**, respectively. Even assigning none
of Site 6's reverse-cycle electricity to the strips and all of Site
10's to the strips leaves Site 6's share higher. The two other strict
runtime-to-share reversals are Sites 7 and 11, and Sites 11 and 12.

| Allocation used for the reverse-cycle electricity | Strict electricity-share orders | Orders that can reverse from the heating-only share | Strict reversals from auxiliary-on time |
|---|---:|---:|---:|
| Any split of the reported reverse-cycle electricity | 40 | 15 | 3 |
| Nominal strip limits with separate runtime budgets | 40 | 15 | 3 |
| Nominal strip limits with one shared auxiliary runtime budget | 40 | 15 | 3 |

Site 12 is the only site where the nominal capacity changes either
share interval. Its conditional upper share falls from **33.51%**
to **32.34%**. Table 13 reports **10.0 kW** average post-defrost
resistance power for that site, while Table 5 gives **9 kW** nominal
capacity. The difference survives the power display rounding. The
nominal bound is a sensitivity assumption and the post-defrost
reading belongs to a separate mode. [NREL Table 5](https://heatpumpdata.energy.gov/system/files/files/cchp-2024-09/Winkler%20Ramaraj%20-%202023%20-%20Field%20Validation%20of%20Air-Source%20Heat%20Pumps%20for%20Cold%20Climates.pdf#page=30) ·
[NREL Table 13](https://www.nrel.gov/docs/fy23osti/84745.pdf#page=80)

## Textual check on Site 4

The report's discussion of Figure 41 describes Site 4's resistance
consumption as primarily occurring during defrost. Interpreting that
description conservatively as defrost resistance electricity at least
equal to heating-mode resistance electricity raises Site 4's expanded
share lower bound to **16.585%**. The bound is twice the smallest
rounded heating resistance energy, 313.5 kWh, divided by its sum
with the largest compressor and reverse-cycle energies, 2,901.5 and
565.5 kWh. This gives two additional strict runtime reversals,
Sites 1 and 4 and Sites 4 and 10, for **five** under the textual
condition. The check uses the authors' qualitative description and
does not digitize the bars.
[Author discussion, §5.4](https://heatpumpdata.energy.gov/system/files/files/cchp-2024-09/Winkler%20Ramaraj%20-%202023%20-%20Field%20Validation%20of%20Air-Source%20Heat%20Pumps%20for%20Cold%20Climates.pdf#page=66) ·
[Conditional exact values](nrel-auxiliary-energy-share-figure-41.json)

The denominators are limited to the reported compressor, resistance
and reverse-cycle electricity categories. The gas-backup site stays
unranked because its fuel was unmetered. The hourly CSV could not be
read through the available transports. Mode-specific meter attribution
and net useful heat during reverse-cycle operation remain open.
[DOE data catalogue](https://heatpumpdata.energy.gov/data/studies/nrel-field-validation-air-source-heat-pumps-cold-climates-2021-2023)

The frozen table calculation reproduced byte for byte. The independent
audit enumerated 264 polytope vertices, verified all 33 site boundary
envelopes and checked the 55 pairs. The native EN-04 verifier separately
replayed 1,296 rows and reconciled 31,104 modeled intervals.
[Method](../../../../successors/nrel-auxiliary-energy-share-v1/README.md) ·
[Verification](nrel-auxiliary-energy-share-verification.json)
