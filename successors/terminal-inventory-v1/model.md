# Terminal inventory of the unchanged EN-04 heat schedules

This is a finite-horizon, authored one-zone RC calculation. Source card and
accepted parent roles stay unchanged. No new weather, calibration or plant
measurement is supplied. Source outcomes and controls are exposed.

Let C T' = H(Tout-T)+g+Q u, tau=C/H, target T*, horizon F=48h,
weather period P=24h and Tout=air+A cos(omega t+phi). Let N be the
unchanged switched-heat solution with mean outdoor air and N(0)=T*.
Write e(t)=exp(-t/tau), a=e(F), beta=2 pi tau/P and G=1/sqrt(1+beta²).
All temperatures use degrees Celsius; differences use kelvin; C is kWh/K,
H is kW/K, heat rates kW and time hours. Angles are radians.

The integrating-factor solution with initial offset eta is

    T(t)=N(t)+e(t) eta+A [Cc(t) cos(phi)-Cs(t) sin(phi)]
    Cc=(cos(omega t)+beta sin(omega t)-e(t))/(1+beta²)
    Cs=(sin(omega t)-beta cos(omega t)+beta e(t))/(1+beta²).

Since F is exactly two weather periods, d=N(F)-T* gives

    T(F)-T(0)=d-(1-a) eta
               +A(1-a)(cos(phi)+beta sin(phi))/(1+beta²).

For the PARENT independent rectangle eta in [-rho,rho], the sharp minimum
and maximum residuals are d +/- (1-a)(rho+A G). Each endpoint is attained
by an initial endpoint and one fixed weather phase. Each reported extremum
has its own rational enclosure; a broad enclosing box alone cannot certify
a zero crossing. Stored heat change is C times this residual. A strict
positive/negative support is universal over that rectangle; both signs
certify existence of terminal matching, not universal closure.

For EACH phase there is a unique fixed point of the 48h affine state map:

    c=d/(1-a)
    eta_star(phi)=c+A(cos(phi)+beta sin(phi))/(1+beta²).

The denominator is strictly positive. Its full phase range is c +/- A G.
These are symbolic exact states. A numerical enclosure of c does not make
its midpoint an exact initialization command. When A>0, one initial state
independent of phase cannot close all phases. This correlated family is a
different scenario from the parent's independent initial rectangle.

The corresponding trajectory simplifies to

    T_closed(t)=B(t)+A[cos(omega t+phi)+beta sin(omega t+phi)]/(1+beta²)
    B(t)=N(t)+e(t)c, B(0)=B(F)=T*+c.

B is monotone on each constant-heat hold, so checking EVERY hold endpoint
finds its exact extrema. Across arbitrary fixed phase, the weather radius
at any endpoint is A G. Therefore min(B)-A G >= lower comfort and
max(B)+A G <= upper comfort certifies continuous comfort for every phase
of THIS closing family. A strict reverse inequality at an endpoint proves
existence of one fixed phase violating comfort there. It says nothing about
whether that phase also lies within the permitted initial band.

Band support is reported separately: all phase initials inside the band,
none, some, or an unresolved equality. For rho=0 a few exact phases can
intersect the singleton; "some" is not a probability or phase measure.
Joint certification requires all phase initials inside AND all-phase comfort.
No partial-band impossibility is inferred from a family comfort violation.

The signed environmental heat is the integrated ledger

    Qenv = C [T(F)-T(0)] - g F - Q on_hours.

Positive Qenv denotes net heat into the zone. Exact closure sets its first
term to zero. Since outdoor weather averages exactly to air over F,
the exact closed-family average temperature is

    air+g/H+(Q/H) on_hours/F.

It need not equal T*: the final control hold can be truncated. Neither heat
input nor switching is retuned. Repeating that truncated sequence can alter
dwell at its boundary and is NOT certified here. No COP, electrical saving,
controller, probability, parameter uncertainty, downstream admission or
physical operating authority follows.

Primary arithmetic reuses the pinned finite-start 64bit positive-series
exponential; the numerical audit uses its 96bit alternating-series engine,
another pi identity and its independently constructed schedule. Primary
forms B=N+e c; audit propagates B directly from T*+c. Shared exact interval
operations and source joins are disclosed. Auditing all endpoints checks the
new numerical statement, not the parent continuous-cover certificates.
