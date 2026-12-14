# Historical inputs for multi-hour room forecasts

This successor holds the one-hour room fits and the admitted windows
fixed. It compares holding all origin drivers, using recent same-clock
profiles, and blending the profiles with the origin. Persistence and
the frozen direct HVAC model remain alongside these recursive forecasts.

For each later input, the profile averages the admitted slots at the
same UTC hour over the seven previous days. Every contributing edge
must be complete by the forecast origin.
An empty set repeats the origin. The first step always uses the
recorded origin inputs. The damped blend gives the origin weight
`rho**lead`. A separate decay for outdoor temperature, electrical
power and duct temperature difference minimizes exact driver squared
error on earlier complete twelve-hour windows. Every candidate and
its loss is recorded. The same three selected coefficients are used
at every test horizon for the given room.

An independent calculation recovers each quadratic in the blend
weight from the losses at weights 0, 1/2 and 1. It verifies the entire
decay grid. A second endpoint calculation expands the thermal recursion
as an affine sum of initial temperature and hourly drivers, with each
driver weighted by the remaining powers of the fitted carry factor.

The retrospective diagnostic changes outdoor temperature and the two
HVAC inputs separately, then together. Holding the other inputs
constant exposes how each substitution changes the error of the same
linear recursion. The diagnostics use future observations under the
recorded control sequence. Each reported arm scores the same observed
room temperature at the endpoint.

## Replay

Use the exact protocol digest from the
[owner receipt](../../docs/results/2026/11-25/nist-room-forcing-verification.json).

```sh
python3.12 -B -m unittest discover -s tests
python3.12 -B run.py replay --freeze-sha256 <recorded-freeze-sha256>
```

The [NIST archive](https://pages.nist.gov/netzero/data.html) supplies
Year 1 hourly averages in one dwelling with simulated occupancy.
The model assumes the origin aggregate is available at issue time.
Validation at a different dwelling and controller, and any connection
between the duct-temperature signal and delivered heat, remain open.
