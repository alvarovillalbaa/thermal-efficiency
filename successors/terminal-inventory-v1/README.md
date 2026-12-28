# Finite terminal thermal inventory

EN-04 successor 1.0.0 closes a missing accounting condition in the accepted
48h finite-start model. It retains every source schedule and all324parent
roles; it does not change their22comfort certificates or302point violations.

The [findings](../../docs/results/2026/11-21/terminal-inventory-findings.md)
report59strictly positive and61strictly negative terminal inventory supports,
with204supports spanning zero. The exact phase-correlated closing family
has72all-phase comfort certificates;14roles also support every required
initial state inside their declared bands. This is a different initialization
scenario from the parent's independent rectangle.

Read the [derivation](model.md), [frozen protocol](protocol.json),
[source review](source-review.md), [study](results/study.json) and
[independent numerical audit](results/audit.json). Exact tables and whole-record
refusal controls are linked in the findings. The
[owner receipt](../../docs/results/2026/11-21/terminal-inventory-verification.json)
and [portfolio receipt](../../../docs/results/2026/11-21/terminal-inventory-verification.json)
bind source,code,results and preserved prior bytes.

Replay without installing an environment, from the repository root:

```sh
python3 -B successors/terminal-inventory-v1/study.py replay --freeze-sha256 d6ebd766bb3a72aaed7998a82df8c30ea90101f6ce43314722196de3dbb78d71 --study-sha256 aa4c12080bb0ca9d75c9c39d16ca55991bbd6e9279297b72d723b4f9ef3cf875
python3 -B successors/terminal-inventory-v1/audit.py replay --freeze-sha256 d6ebd766bb3a72aaed7998a82df8c30ea90101f6ce43314722196de3dbb78d71 --study-sha256 aa4c12080bb0ca9d75c9c39d16ca55991bbd6e9279297b72d723b4f9ef3cf875 --audit-sha256 62a0f70534b1074e5e4ab5352b828662fa6d16f8e7f8203876286aa989bd57a8
python3 -B tools/analyze_terminal_inventory.py --check
python3 -B tools/check_terminal_inventory.py negative --check
```

An enclosure midpoint is not an exact initialization command. No phase
sensing,measured uncertainty,electrical saving,physical validation,repeated
schedule/dwell validity or downstream operating authority is supplied.
Future work needs a supported initialization/sensing/plant model and independent
thermal/electrical observations before empirical or consumer admission.
