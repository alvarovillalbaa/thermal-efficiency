# Finite-start comfort under unknown weather phase

The [protocol](protocol.json), [inputs](inputs.json) and
[derivation](reference.md) retain the parent's 108 minimum-period weather cases
and cross them with three authored initial-temperature bands. Heating starts
on at t=0. Each of 324 cases receives a continuous 48-hour certificate, a
strict point violation witness or an explicit unresolved outcome.

The sharp phase response starts from zero at the declared physical initial
temperature. A complete hold-wise binary cover verifies all times without a
time-grid maximum claim. The separate audit imports neither kernel nor study.
Sources and first outcomes remain immutable; scientific corrections require a
successor and deviation. No original trajectory or electricity ledger changes.

```sh
python3.11 -B study.py capture --freeze-sha256 FREEZE
python3.11 -B audit.py capture --freeze-sha256 FREEZE --study-sha256 STUDY
python3.11 -B study.py replay --freeze-sha256 FREEZE --study-sha256 STUDY
python3.11 -B audit.py replay --freeze-sha256 FREEZE --study-sha256 STUDY --audit-sha256 AUDIT
```

Execution is offline and standard-library only. Synthetic initial bands and
weather do not establish physical calibration, electrical savings, infinite
time comfort, terminal-inventory matching or EN05/EN03 admission.
