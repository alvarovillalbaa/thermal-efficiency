# Constant parameter boxes from an arbitrary-input comfort certificate

Retain the [source thermal boundary](../heat-disturbance-v1/reference.md):
C0 T'=H0(Tout-T)+F(t), F=g+Q u(t), positive constant C0,H0 and an unchanged
48-hour heat tape repeated forever. The outdoor sinusoid has period 24 hours
and one unknown fixed phase; the original initial band is independent of it.
The accepted lower D guarantees closed comfort [l,u] for every measurable
added net heat d with |d|<=D, all original phases/initial states and all times.
Those source certificates are pinned premises, not newly generated data.

The [MIT integrating-factor handout](https://ocw.mit.edu/courses/18-03sc-differential-equations-fall-2011/ec99d6c64d562537e7d01708f075f1ae_MIT18_03SCF11_rec_04s5.pdf),
page 1, was reopened for the linear homogeneous/particular solution context.
The parameter-box extension and exclusion below are derived locally. No
external plant coefficient or empirical tolerance is imported.

## Exact residual representation

Let C1=C0 rC and H1=H0 rH be unknown positive constants with
rC in [1-c,1+c], rH in [1-h,1+h], and 0<=c,h<1. The actual model retains
the same Tout,F and actual initial temperature:

    C1 T'=H1(Tout-T)+F.

Rewriting it through C0,H0 adds the exact residual

    R(T,t)=H0(rH/rC-1)(Tout-T)+(1/rC-1)F(t).

There is no parameter fit, small-perturbation approximation or missing C1
factor. The bounds concern constant parameters. A physically varying heat
capacity may require additional energy terms; it is not covered here.

Let M bound |Tout-T| for T in [l,u], every time and weather phase, and let
Fmax=max(|g|,|g+Q|). The source on/off heat input gives this continuous-time
bound exactly. The full box obeys

    |rH/rC-1|<=(c+h)/(1-c), |1/rC-1|<=c/(1-c),
    |R|<=Deff=[(c+h)H0 M+c Fmax]/(1-c).

The primary uses these rational coefficients. Independently, for fixed rC
the absolute-value sum is convex in rH; for fixed rH it is convex in
x=1/rC over its positive reciprocal interval. Its maximum is therefore
among the four corners. The secondary enumerates those corners and obtains
the same Deff. This is a whole-box argument, not a sampled trajectory check.

## Why the sufficient frontier includes equality

A direct statement that R is bounded while T stays comfortable would be
circular. To avoid this, let Pi be projection onto [l,u] and define
Rtilde(T,t)=R(Pi(T),t). It is globally bounded by Deff and globally Lipschitz
in T. The nominal equation with this residual has a unique global scalar
Caratheodory solution: the tape is bounded, has locally finite switches,
and weather is continuous. Along this solution Rtilde is an admissible
measurable net-heat input.

If Deff<=D, the existing all-input comfort certificate puts that solution
inside [l,u] at every time. Projection is consequently identity along the
whole solution. It therefore solves the actual constant-parameter equation;
uniqueness identifies it with the actual trajectory. This proves closed
comfort even at equality and when an initial state is on a comfort boundary.
The projection is a proof extension, not an implemented feedback controller,
clipped physical temperature or changed useful-heat command.

Cross-multiplying the positive 1-c gives the closed sufficient half-plane

    (Fmax+H0 M+D)c+(H0 M)h <= D.

It gives the three reported exact rational sufficient radii:

    c_only=D/(Fmax+H0 M+D),
    h_only=D/(H0 M),
    common=D/(Fmax+2H0 M+D).

The ambient parameter domain still requires c,h<1. These are boundaries of
this sufficient test using the accepted lower D, not maximal actual plant
tolerances or metrologically justified uncertainty intervals.

## A worked closed-boundary control

For an authored toy plant H0=1, outdoor 0, constant F=1, comfort [0,2]
and initial band [1/2,3/2], every added |d|<=1 preserves comfort. Thus D=1,
M=2,Fmax=1 and the sufficient frontier is 4c+2h<=1. The box c=1/8,h=1/4
has Deff=1 and is certified at equality by the projection argument. This
toy is a T2 algebra/ODE control, not a calibrated building example.

## Periodic-mean obstructions

Every constant positive C1,H1 has contraction exp(-H1 Fperiod/C1) in (0,1)
over the unchanged 48-hour forcing period, hence a unique attracting periodic
response. Integrating its equation over a full period gives

    mean(Tper)=mean(Tout)+mean(F)/H1=air+mean(F)/H1.

The mean is independent of C1 and fixed weather phase. Crucially, mean(F)
uses the actual truncated 48-hour tape's on-hours. The ideal infinite-cycle
duty can differ after the final truncated segment and is not substituted.
The primary uses cycle/remainder arithmetic; the secondary sums alternating
holds and reconciles every source on-hour and hold count.

If either allowed endpoint H1=H0(1-h) or H0(1+h) gives a mean strictly outside
closed comfort, select that H1 and C1=C0, a legal member of the box. A periodic
trajectory entirely inside comfort cannot have such a mean. Uniform attraction
then implies an eventual finite violation from any original initial state,
for each fixed phase. The study records the strict mean margin and parameter
member, not a concrete phase/time point, earliest violation or physical event.
Equality of mean with a comfort bound is not a refutation.

## Retention and proof limits

Every parameter box contains the nominal C0,H0 member. The 302 existing
strict nominal violations therefore refute every such universal box, with
their exact source case/witness retained by hash. The 22 nominally admitted
roles receive the new sufficient frontier. A box beyond that frontier without
a strict mean obstruction stays unresolved. Dwell is a separate unchanged
property of the commanded tape; no real actuator behavior follows.

The numerical audit uses separate tape and corner reconstruction but shares
Fraction, strict source I/O, metadata counts, parent evidence and this written
argument. Old continuous covers are accepted pinned premises and are not
claimed as new independent replays. Formal/human mathematical review, plant
calibration, actual parameter drift, electrical savings, equipment qualification
and downstream operating authority remain open.
