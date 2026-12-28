# Radiant-read uncertainty in the NIST Year 2 spacing study

The archived 19 h schedule fails as soon as admitted radiant readings
can move independently by ±1 µK. A complete exclusion at ±6 µK applies
to every schedule with at least 19 elapsed hours between added reads.
The maximum integer radius for that spacing is between 0 and 5 µK.
The search at ±3 µK reached its registered 65,536-node limit. The
archived 18 h schedule passes at ±77 µK and fails at ±78 µK.

| Schedule | Extra requests | Largest certified passing radius | First certified failing radius |
| --- | ---: | ---: | ---: |
| Archived 18 h | 146 | 77 µK | 78 µK |
| Archived 19 h | 140 | 0 µK | 1 µK |
| Any 19 h schedule | Variable | 0 µK | 6 µK |

The Year 2 UTC alignment 0 replay has 3,232 scored issues and 1,617
scored baseline requests. Both rooms have an admitted archived input
at every scored issue. The frozen one-hour model responds to a 1 K
change in the radiant input by about 0.868 K in the living room and
0.806 K in the bedroom before rounding. At ±1 µK the 19 h witness
exceeds the living-room and bedroom absolute-error sum limits by
1,466 µK and 128 µK respectively. The 95th-percentile criteria still
pass. At ±78 µK the 18 h witness exceeds the living-room sum limit by
99 µK. The 18 h case gives an attained radius for that schedule.

The endpoints follow from monotone rounding of each one-step predictor.
The worst absolute error for a requested issue is attained at one of
the two input endpoints. Offsets are independent across issues and
rooms, so the worst per-issue errors can all occur together in this
model. The registered 19 h search proves 15 radii excluded, including
a 31,667-node proof at 6 µK. A literal replay of both endpoint predictions
and reverse-time checks of the branch bounds verify the result.
The first audit raised an error when loading search weights.
[Audit revision 1.0.1](../../../../successors/nist-room-radiant-robustness-v1/audits/v1.0.1/README.md)
retains that failure and fixes weight loading at the audit boundary.

The radii quantify sensitivity to independent offsets added after
quantization and screening. The archive's targets, driver values,
baseline requests and hourly comparison stay nominal. The schedule
search uses realized forecast errors. Instrument calibration, screening
errors, correlated effects and prospective scheduling need separate
evidence. These results concern one building and one calendar.

[Study protocol](../../../../successors/nist-room-radiant-robustness-v1/README.md) ·
[Results](../../../../successors/nist-room-radiant-robustness-v1/results/study.json) ·
[NIST NZERTF archive](https://pages.nist.gov/netzero/data.html)
