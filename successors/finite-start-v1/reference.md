# Finite initialization and unknown fixed weather phase

The [parent](../weather-phase-v1/reference.md) assumes the bounded response
from the infinite past. This successor instead fixes the physical temperature
at t=0 in [Tstar-rho,Tstar+rho], independently of one unknown weather phase.
It prescribes the inherited minimum-period cycle with a full on phase starting
at zero, then alternates on and off through 48 hours. The source C,H,Q,g,mean
air,comfort,duty and Lmin remain unchanged. The new horizon and initial bands
are authored sensitivities. This initialization/control-phase choice is a new
scenario; it does not invalidate the old steady-state certificates.

Let tau=C/H and omega=2*pi/P. Let N(t) be the same held-heat trajectory with
constant mean outdoor temperature and N(0)=Tstar. For any initial offset
eta in [-rho,rho], linearity and the integrating factor give

```
T(t,eta,phi)=N(t)+eta*exp(-t/tau)+A*(Cc(t)*cos(phi)-Cs(t)*sin(phi))
beta=tau*omega, e=exp(-t/tau)
Cc=(cos(omega*t)+beta*sin(omega*t)-e)/(1+beta^2)
Cs=(sin(omega*t)-beta*cos(omega*t)+beta*e)/(1+beta^2).
```

Both response coefficients vanish at zero. Differentiating them gives the
unit cosine/sine forced RC equations with zero initial condition. Expanding
the two squares, using cos^2+sin^2=1, proves

```
R(t)=A*sqrt(Cc^2+Cs^2)
    =A/sqrt(1+beta^2)*sqrt(1+e^2-2*e*cos(omega*t)).
Tminus(t)=N(t)-rho*e-R(t)
Tplus(t) =N(t)+rho*e+R(t).
```

These envelopes are sharp at each t: choose the initial endpoint and align
the unit vector (cos(phi),-sin(phi)) with (Cc,Cs), or its negative. The
maximizing phase can differ with t. The universal statement "for every one
fixed phi, every initial eta and every t in [0,48]" is equivalent to requiring
the pointwise envelopes inside comfort at every t. A single strictly violating
point therefore proves existence of a fixed phase/initial endpoint that fails;
it does not imply all phases fail. No online phase inference is performed.

For stable arithmetic near zero, use
`1+e^2-2*e*cos = (1-e)^2+2*e*(1-cos)`; the audit instead uses
`(1-e)^2+4*e*sin^2(omega*t/2)`. Unlike the steady amplitude A*G, this
transient radius can exceed A*G. Using a steady weather waveform and then an
independent initial-error band would describe a different set of initial states.

On each constant-heat hold, N(t)=E+(N(left)-E)*exp(-(t-left)/tau), with
E=mean_air+g/H+Q*u/H. This function is monotone (or constant), so endpoint
intervals bound its complete range. R(t) is bounded using ordered exponential
endpoints, cosine extrema at exact multiples of P/2 and rational square roots.
Together with rho*exp(-left/tau), these bounds enclose Tminus/Tplus on a whole
subinterval. A dyadic bisection cover accepts only cells wholly inside comfort.
The compact preorder tree uses 0 for a leaf and 1 followed by its two children
for a split; the auditor reconstructs and checks every closed leaf interval,
all boundaries and all holds. Switches have continuous temperature.

Point witnesses are tested before subdivision. A depth-12 cell that remains
unclassified yields UNRESOLVED. A certificate covers the complete finite
horizon, not every longer period or arbitrary switching. A failed Lmin startup
does not inherit the parent's steady-state exclusion of all larger periods.
No optimization over period, control phase or warming procedure is attempted.

Primary exp(-x) uses a positive degree-20 polynomial for exp(x/16), a positive
geometric tail (x/16<=1/8), reciprocal bounds and four interval squarings.
The audit brackets exp(-x/8) by degree-40/41 polynomials with opposite signed
Lagrange remainders and squares three times. Cosine uses a degree-46 Taylor
polynomial with the absolute degree-48 remainder; the audit uses a degree-55
sine expansion at the half angle with a degree-57 remainder. Independent pi
identities and outward rational/dyadic rounding complete both calculations.
The audit shares the written ODE and norm argument, not the primary numerical
kernel. This is checked mathematical reasoning without a formal proof assistant.

Initial bands are not empirical uncertainty distributions. Useful heat is
assumed immediately available, as in the source. Electrical input, COP,
startup transients, sensor error, humidity, defrost, multi-zone behavior and
physical warm-up are not identified. Different finite terminal temperatures
carry different stored heat; this work reports no matched-inventory energy
saving, downstream flexibility offer or permission to operate equipment.
