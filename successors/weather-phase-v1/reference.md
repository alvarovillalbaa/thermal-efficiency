# Unknown weather phase in the continuous RC cycle

The [source derivation](../compressor-cycle-v1/reference.md) supplies the unique
constant-forcing cycle T0(t), its monotone on/off phases and its strictly
period-increasing excursions about the mean target. Its C,H,Q,mean air,heat gain,
comfort band,duty and dwell pairs remain unchanged. New outdoor amplitudes and
the24hperiod are authored sensitivities. No equipment observations are added.

Let tau=C/H,omega=2*pi/24 and air=mean_air+A*cos(omega*t+phi). Linearity gives
the unique bounded response from the infinite past:

```
T(t,phi) = T0(t) + a*cos(omega*t+phi) + b*sin(omega*t+phi)
a = A/(1+(tau*omega)^2)
b = A*tau*omega/(1+(tau*omega)^2)
G = 1/sqrt(1+(tau*omega)^2).
```

Substitution gives a+tau*omega*b=A and b-tau*omega*a=0;the oscillation amplitude
is A*G. Therefore,over every phase and all time,the sharp universal envelope is
`[Tmin(L)-A*G,Tmax(L)+A*G]`. Sufficiency follows by bounding both terms. Necessity
follows by choosing a phase that puts the sinusoidal response peak at a maximum
of T0,or its trough at a minimum. The two worst phases may differ. A failed
universal certificate means some phase violates comfort;it does not mean every
phase does. No commensurability between L and24h is needed for this argument.

For positive L the source Tmin strictly decreases and Tmax strictly increases.
Thus minimum dwell gives Lmin=max(on_min/d,off_min/(1-d)),and a robust failure
there excludes every longer L in this same family. If the limiting modulator
20C already fails after adding A*G,no positive cycle can be robust. Zero is
only an analytic limit. Otherwise the unique limiting period is bracketed by
all retained bisection queries. No irregular switching or feedback policy is
excluded by a failure of this restricted family.

For each base-feasible dwell pair,the largest amplitude compatible with any
allowed period is `Acrit=min(Tmin(Lmin)-low,high-Tmax(Lmin))/G`. This bound is
sharp by the same phase construction and monotonicity. Base-infeasible cases
have no admitted amplitude even at A=0. The same formula applied to each old
near-limit period measures its remaining reserve without changing its period.

The sinusoid has zero long-run mean,and the source cycle has mean20C. Useful
heat therefore retains its long-run mean Q*d. This does not yield the source's
finite-period phase-rotation inventory matching:when L and24h differ,the
weather contribution need not return to its initial value at a cycle boundary.
An arbitrary initial error adds `e0*exp(-t/tau)`,which is outside this certificate.
This work emits no finite commands,initialization procedure or downstream offer.

Primary positive Taylor bounds and an integer-square-root construction enclose
the written equations with exact fractions. The independent audit uses negative
Taylor polynomials and a different arctangent identity for pi,plus rational
root bisection and Decimal100 cycle maps. Taylor remainder signs,positive
denominators,contraction and monotonicity hypotheses are explicit. These are
checked authored mathematical arguments,not a formal proof assistant or
physical confidence interval. Continuous forcing affects real COP and startup
physics;no new electrical or savings comparison is inferred from this thermal
superposition. Sensor error,humidity,defrost,multi-zone dynamics and calibration
remain outside the model.
