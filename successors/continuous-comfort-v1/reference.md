# Continuous discomfort on held source commands

The native `comfort_kh` is an end-of-interval rectangular approximation. This
successor leaves that metric and all original statuses intact. It reconstructs
the one-zone equation on the same recorded actual heating/cooling, gains and
outdoor holds, and measures the continuous functional of that reconstructed path.

With C in kWh/K, H in kW/K and time in hours:

`C*T' = H*(outdoor-T)+internal+heating-cooling`;
`theta = outdoor+(internal+heating-cooling)/H`, `lambda=H/C`;
`T(t)=theta+(T_start-theta)*exp(-lambda*t)`.

Source binary64 coefficients are interpreted as exact real inputs. Their
arithmetic is not rounded back to binary64 at hourly boundaries. State is carried
as an outward enclosure from the original initial temperature. This reconstructs
a continuous **held-command** trajectory; it does not execute a changed feedback
policy or assert bit-identical native intermediate states. Every reconstructed
endpoint must stay within1e-9K of the recorded native endpoint. That numerical
guard is unrelated to physical sensor error or comfort tolerance.

The trajectory in each hold is monotone (or constant). Its endpoints therefore
bound every interior temperature, including when start and equilibrium have
interval enclosures. For a bound B, a signed primitive on [a,z] is

`integral(T-B) = (theta-B)*(z-a) + (T_start-theta)*(exp(-lambda*a)-exp(-lambda*z))/lambda`.

The discomfort functional is the occupied-time integral of
`max(lower-T,0)+max(T-upper,0)`. Endpoints inside the band at the end of a hold
do not rule out earlier discomfort; a held path can cross one or both band edges.
This also motivates retaining positive-violation hours and the maximum occupied
deviation, rather than inferring continuous service from the last endpoint.
Boundary equality has zero deviation and is not positive-violation time.

The primary solver classifies each subinterval using the hull of its two endpoint
enclosures. An entirely positive deviation uses the exponential primitive; an
entirely nonpositive deviation contributes exactly zero. Ambiguous cells split
dyadically until depth44, or stop earlier if state uncertainty dominates temporal
variation. A terminal ambiguous cell retains the rectangular enclosure of its
entire positive part and a duration enclosure from zero to cell length. It is
never counted as a sampled point or discarded. Node limits refuse excessive
work, and frozen width gates can retain unresolved results. Initial-state boxes
remain boxes and are never replaced by their displayed midpoint.

Directed Decimal60 elementary arithmetic and exact Fraction inputs give outward
bounds. For exp(-x), scale exact nonnegative x to at most1/4. Bound exp(x) using
the positive sum through degree32 and tail at most term33/(1-x/34), then invert
and square outward. Cache keys are exact rational exponents; caching changes no
coefficient or bound. The stable affine state expression preserves exact
structural equilibria. Current numerical precision is not physical uncertainty.

The independent numerical implementation carries its own Decimal80 state, uses
its own primitive and solves a crossing analytically using
`t=ln((T_start-theta)/(B-theta))/lambda`. It imports no primary integrator or
interval operations. Every phase and aggregate is compared to primary bounds;
the independent residual is checked separately against1e-60kWh because finite
nearest arithmetic is not an exact zero certificate. Physics, source decoding,
held-command semantics and analytic derivation remain shared assumptions.

Zone energy is checked continuously too:
`C*(T_end-T_start)=(internal+heating-cooling)*dt+H*integral(outdoor-T)`.
Environmental exchange is signed. This is a zone balance, not a new full-plant
energy ledger: the native compressor, store, backup, auxiliary, shortfall and
terminal-state findings remain authoritative for their source study.

All1296 source rows remain scheduled. Heating/cooling supply864 building rows
and20736 holds;432 process rows are explicitly not applicable because their
service is heat rate and loop conditions rather than a simulated zone temperature.
Their old shortfalls and statuses remain untouched; zero discomfort is not
imputed as successful process service. Occupancy is read from each hash-verified
native scenario. This source matrix uses occupied hours throughout, but the
integrator also verifies unoccupied state carry in authored controls.

The inherited1e-6Kh comfort threshold and1e-12Kh comparison guard are descriptive
numeric diagnostics. They cannot reclassify overall feasibility or clear other
service failures. Reused weather/parameters, architectures, controllers and
faults are correlated designed cases, not independent buildings or observations.
No measured comfort, humidity/ventilation, cycling, sensor response, equipment
performance, climate transfer, BOPTEST/EnergyPlus execution or operating authority
is established. This change does not repair the failed surrogate or supply the
storage-gated EN05 full study.
