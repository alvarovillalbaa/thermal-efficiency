# Simultaneous NREL runtime-rank reversals

At **2 °F** of average displacement from the equal-bin weather
reference, seven of the 55 NREL site comparisons can reverse
individually through the full display rounding range. The
maximum under **one common weather mixture** is **four**.
The three budgets and counts below apply to the same
eleven all-electric sites and six matched bins.
[Individual radius study](nrel-auxiliary-weather-radius-findings.md) ·
[Exact joint method](../../../../successors/nrel-joint-weather-reversals-v1/README.md)

| Transport budget | Individually reversible pairs | Maximum under one common mix | Subsets attaining that maximum |
|---|---:|---:|---:|
| 0.5 °F | 3 | 1 | 3 |
| 1 °F | 4 | 2 | 3 |
| 2 °F | 7 | 4 | 1 |

At 2 °F the unique four-pair subset is **1–5, 4–6, 4–7
and 6–7**. An attaining mix moves one sixth of the heating
time from 10 °F to 18 °F and one sixth from 14 °F to 18 °F.
It leaves the three warmest bin weights at one sixth each.
The narrowest adverse-rounding reversal in that witness is
**0.217 percentage points** of auxiliary runtime. If all seven
individually reversible pairs are required to flip, even the
best common mix leaves at least one adverse contrast on the
original side of zero by **2.866 percentage points**.

The audit rechecks all 55 individual exclusions or transport
bounds and 149 joint subset certificates. For each subset it
verifies one attaining mixture and a matching weighted
transport bound. The first capture failed to encode rational
values. Version 1.0.1 preserves that failure and writes the
same calculations as exact rational strings. These are
modeled redistributions of the published auxiliary heating
runtime outside defrost. Actual weather exposure, electricity
use and equipment attribution require separate evidence.
[Exact joint results](../../../../successors/nrel-joint-weather-reversals-v1.0.1/results/study.json) ·
[Replay and audit](nrel-joint-weather-reversals-verification.json) ·
[Encoding correction](../../../../successors/nrel-joint-weather-reversals-v1.0.1/README.md)

To reproduce the receipt from the repository root, run
`python3.12 -B tools/verify_nrel_joint_weather.py` with
`--replay-python` pointing to an existing Python 3.11 executable
and `--freeze-sha256` and `--study-sha256` set to the receipt pins.
