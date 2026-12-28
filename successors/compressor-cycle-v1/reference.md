# Periodic compressor duty, dwell and electrical power

The [source model](../../docs/references/model.md) has a first-order zone and
continuous useful-heat commands. The [causal card](../causal-zone-envelope-v1/card.json)
supplies this study's exact decimal C,H,full heat,COP map and auxiliary values.
This successor asks about one full-output on phase and one off phase per cycle.
It does not rewrite source trajectories or add a real equipment parameter.

[EnergyPlus26.2 coils](https://bigladdersoftware.com/epx/docs/26-2/engineering-reference/coils.html#single-speed-electric-heat-pump-dx-air-heating-coil),
read2026-11-19, describes part-load correction for compressor cycling. It
motivates distinguishing cycling from steady operation;no EnergyPlus curve,
startup coefficient or manufacturer dwell limit is imported. Our added startup
energy is a transparent authored loss outside the useful zone,not that model.

## Exact constant-forcing periodic solution

With hours,kW,kWh and degrees C, let C*T'=H*(Ta-T)+g+Q*u,where u is0or1.
Write B=Ta+g/H,A=B+Q/H,lambda=H/C,delta=A-B>0. Match the modulator at T*=20C:
q=H*(T*-Ta)-g, d=q/Q in(0,1). For periodL>0,the on duration isdL and the
off duration(1-d)L. Let p=exp(-lambda*dL),r=exp(-lambda*(1-d)L),e=exp(-lambda*L).
The unique periodic extremes are

```
Tmax = B + delta*(1-p)/(1-e)
Tmin = B + delta*(r-e)/(1-e).
```

The on/off maps are contractions with producte<1. Tmin<T*<Tmax;on heats
strictly and off cools strictly,so these extremes bound the entire trajectory.
Integrating the zone equation over one period gives meanT=B+delta*d=T*.
Useful heatqL,internal heatgL and environmental exchangeH*(Ta-T*)L sum to
zero zone-inventory change. The cycle and constant modulator supply identical
mean/useful heat and stay within the same declared band when admitted.

There is a unique upward T* crossing during the on phase,at
tc=(C/H)*ln((A-Tmin)/(A-T*)). Choose that crossing as the period origin.
The rotated sequence returns exactly to T* afterL,so initial and terminal zone
inventory match the modulator. This is an analytical phase construction;no
finite hardware command or numerically snapped state is emitted. Integrals and
one startup per whole period are invariant to this phase shift. The startup
pulse may wrap the period boundary,with both pieces included.

## Continuous period exclusion and maximum

Put z=lambda*L. The fraction(Tmax-B)/delta is
integral(0..d,exp(-zt)dt)/integral(0..1,exp(-zt)dt).
Under this positive density its derivative in z is
-Cov(1[t<=d],t)>0. The corresponding Tmin fraction is the probability of
t>=1-d,whose derivative is strictly negative. Strict signs follow from
0<d<1 and positive probability on both sides of each cut. Thus Tmax increases
and Tmin decreases withL. AtL→0 both tend toT*,which is strictly inside the
band;asL→infinity,Tmax→A andTmin→B. Registered inputs certify B<lower<T*<upper<A.
Consequently exactly one maximum comfort-admissible period exists,with the
first bound hit defining it. Bisection brackets this limit continuously.

Minimum durations require
Lmin=max(min_on/d,min_off/(1-d)). A comfort failure atLmin excludes every
longer cycle in this family. A pass supplies a full continuous-trajectory
certificate. This does not exclude irregular switching,other heat amplitudes,
different setpoints or another physical plant.

## Electrical comparison and startup threshold

Controls drawp0 continuously;active pumps/fans drawpa only while on. Compressors
use useful heat/COP,with fixed COP from the same source map. Each startup adds
Es electrical kWh outside the useful zone,uniformly over the first minute of
the physical on phase. Every registered minimum on duration exceeds that minute.

```
p_mod = q/COP+p0+pa
p_cycle_mean(L) = q/COP+p0+d*pa+Es/L
p_cycle_peak = Q/COP+p0+pa+Es/startup_duration
p_cycle_mean-p_mod = Es/L-(1-d)*pa.
```

ForEs>0 the least mean input over an admitted cycle family occurs at its
largest comfort-admissible period;forEs=0 every admitted period has the same
mean input. The break-even startup energy is Es*=(1-d)*pa*Lmax. Bounds forLmax
propagate in the conservative reciprocal direction to electrical input.
An admitted rational lower bracket endpoint supplies an actual feasible cycle
whose input approaches that optimum within a reported bound.

Setting the cap top_mod exposes the distinction between mean and instantaneous
electrical demand. A mean comparison cannot certify a feeder or event cap.
Peak includes the assumed finite startup pulse;it is a model peak,not an inrush
measurement. A binary cycle with lower modeled input has saved duty-dependent
auxiliary energy under these assumptions;it has not improved measured COP.

## Arithmetic, controls and limits

Primary decay bounds invert a positive degree64Taylor sum with a rigorous
geometric tail. Independent bounds use even/odd degree80/81polynomials for
exp(-x),whose Lagrange remainders have opposite signs. All interval arithmetic
is rational;temperature reports round outward to2^-64C. Decimal100 solves the
same written equations separately as a numerical control. This is not a formal
proof assistant or empirical confidence interval.

As a worked algebraic fixture,ifQ=10,q=2,min_on=1/10h andmin_off=1/5h,
d=1/5andLmin=max(1/2,1/4)=1/2h. Withpa=1/5kW,anEs=1/100kWhstartup breaks
even against a continuously active auxiliary atL=1/16h,independent of COP.
These are explanatory T2numbers,not a registered outcome.

The three constant-forcing profiles,new dwell limits and startup stress cards
are invented sensitivities. No fitted cycling degradation,refrigerant dynamics,
defrost,ventilation,humidity,forecast error,measured inrush,device reliability,
climate transfer or annual saving is established. Exact periodic inventory
matching does not supply a real warm-up procedure. No downstream EN05/EN03offer
or physical operating authority is granted.
