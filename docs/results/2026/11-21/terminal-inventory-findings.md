# Terminal inventory under unchanged 48h heat commands

All324accepted finite-start roles now have sharp terminal heat-inventory
supports under the same27schedules and108weather roles. The
[study](../../../../successors/terminal-inventory-v1/results/study.json) gives
59strictly positive and61strictly negative supports. The other204span zero:
at least one allowed initial-state/phase combination closes the terminal
balance. This is not universal closure of their independent initial rectangles.
No arithmetic boundary remains unresolved in this matrix.

For each fixed weather phase, the 48h affine map has one exact closing initial
state. Its phase range is checked against the original0/0.1/0.25Khalf-widths
and its trajectory against19.5–20.5°Ccontinuous comfort. Among324band joins,
19support every phase-dependent closing initial,120support none and185support
some phases only. "Some" does not imply a probability or nonzero phase measure.
The closing family meets all-phase comfort in72roles and has an existential
comfort violation in252. Only14roles satisfy both universal conditions.

| Outdoor amplitude (K) | All closing initials in band | No closing initial in band | Some phases only | Closing-family comfort passes | Joint passes |
| --- | ---: | ---: | ---: | ---: | ---: |
| 0 | 15 | 66 | 0 | 42 | 10 |
| 1 | 4 | 40 | 37 | 30 | 4 |
| 3 | 0 | 12 | 69 | 0 | 0 |
| 5 | 0 | 2 | 79 | 0 | 0 |

Each row contains81band roles,not81independent experiments. Path evaluation
is shared across amplitudes/bands. The audit examines2,651hold endpoints and
checks3,484primary interval enclosures against a separate exponential/pi
engine and direct closed-state propagation. The two numerical implementations
share source joins,exact interval operations and the written mathematical model.

The parent's22continuous comfort certificates and302point violations remain
unchanged. Eight of the14joint closing-family certificates also have a parent
comfort certificate;the remaining six use the newly correlated initialization
scenario. They do not convert a failed independent rectangle into a pass.
A closing-family comfort violation also need not occur inside the allowed
initial band: partial-band impossibility is not claimed.

For example,the first source role (air−10°C,on/off minima0.05h,A=0,rho=0)
starts exactly at20°C and finishes with a stored-heat change enclosed by
[−0.223948,−0.223947]kWh. Its exact closing initial temperature lies in
[19.947515,19.947516]°C. That closing trajectory passes comfort but the state
is outside the singleton20°Cinitial band. Expanding the band to±0.1K supports
that particular symbolic initial state. Choosing a rounded midpoint does not
prove exact closure.

Closed-family net storage change is symbolically zero. Signed environmental
heat then equals minus commanded heat minus internal gains. No COP or electrical
input is calculated. Fourteen schedules end in a truncated control cycle;
their exact closed mean temperatures differ from20°C. Across27schedules the
mean spans20to125/6°C. The original finite command sequence is retained;
repeating it may violate boundary dwell and is not admitted.

The [derivation](../../../../successors/terminal-inventory-v1/model.md) and
[protocol](../../../../successors/terminal-inventory-v1/protocol.json) precede
the complete matrix. All earlier outcomes were exposed. Sources and review
limits are in the [source review](../../../../successors/terminal-inventory-v1/source-review.md).
This is a conditional RC-model result with authored forcing and initial bands,
without empirical holdout or formal proof-assistant verification.

Exact outputs:

- [324 case rows](terminal-inventory-cases.csv),[27 schedule rows](terminal-inventory-schedules.csv) and [12 denominator summaries](terminal-inventory-summaries.csv):363rows and12,303cells,with rational endpoints and explicit quantifiers.
- [Analysis](terminal-inventory-analysis.json),[independent audit](../../../../successors/terminal-inventory-v1/results/audit.json) and [external pins](terminal-inventory-pins.json).
- [Whole-record corruption controls](terminal-inventory-negative.json):18refusals;[FND provenance checks](terminal-inventory-fnd.json):seven derived artifacts and21unit/payload/producer refusals. These wrappers are not consumer admission.
- [Native checks](terminal-inventory-native.json),[cross-runtime readbacks](terminal-inventory-readbacks.json),[owner receipt](terminal-inventory-verification.json) and [workspace receipt](../../../../../docs/results/2026/11-21/terminal-inventory-verification.json).

Twenty authored T2controls per existing runtime and four exact study/audit
replays pass. Native22units per runtime,1,296main rows,31,104Decimal interval
checks and26FND envelopes pass;historical pilot/source-hash and surrogate
negatives remain intact. Source export and fresh installation were not retried:
the preflight reported5GiBfree against34GiBrequired. Bounded stdlib calculations
and receipts use existing runtimes;no storage exception or unrelated cleanup.

No physical initialization,sensor/phase calibration,parameter uncertainty,
electricity saving,native/EN05/EN03admission,hardware operation,publication or
recovered-laptop merge follows. Next: supported initialization and heat/COP
dynamics,then independently measured finite service and matched terminal
inventory before any operating claim. The portfolio objective remains active.
