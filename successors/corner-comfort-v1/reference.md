# Exact box reduction for all-future RC comfort

Keep the [constant-parameter model](../parameter-box-v1/reference.md):

    C T'=H(Tout-T)+F(t), F=g+Q u(t), C>0,H>0.

The same finite 48-hour command tape repeats exactly, the outdoor sinusoid
has period 24 hours and one unknown fixed phase, and the actual initial
temperature belongs to the original independent band. Useful heat F, its
switch times and the initial temperature distribution are not retuned when
C,H change. The comfort interval I=[l,u] is closed and contains every allowed
initial temperature. In this source cohort Tout(t)<=15<19.5=l for all phases.

The first-page integrating-factor identity in the
[MIT first-order ODE handout](https://ocw.mit.edu/courses/18-03sc-differential-equations-fall-2011/ec99d6c64d562537e7d01708f075f1ae_MIT18_03SCF11_rec_04s5.pdf)
was reopened. It supplies linear-ODE context; the comparison/filter reduction
below is derived here. No source body, plant coefficient or empirical error
budget is imported, and no novelty claim is made.

## Increasing constant capacitance preserves an invariant temperature range

Fix H and a realization of Tout,F,T0. Write tau_i=C_i/H and
q(t)=Tout(t)+F(t)/H. Let T1 solve tau1*T1'+T1=q with T1(0)=T0. If
C2>=C1, set a=tau1/tau2 in (0,1] and let S solve

    tau2*S'+S=T1, S(0)=T0.

Then T2=a*T1+(1-a)*S has initial value T0, and direct substitution gives
tau2*T2'+T2=tau1*T1'+T1=q. Uniqueness identifies it with the actual second
plant. Moreover

    S(t)=exp(-t/tau2)*T0
          +integral_0^t exp(-(t-s)/tau2)*T1(s)/tau2 ds.

All weights are nonnegative and sum to one. If T1(s) stays in closed I for
all s>=0, then S and T2 also stay in I for all times. This holds separately
for every original phase and initial state. It is a range-preservation
statement; it does not assert pointwise monotonicity of temperature in C.
The auxiliary filter is a proof identity, not a modified physical controller.
No time-varying capacity or altered stored-energy law is introduced.

## Extreme conductances bound the whole interval at minimum capacity

Fix C=Clo and one phase/T0. Suppose TloH and ThiH, the trajectories at Hlo
and Hhi, are both in I for all times. For any H in [Hlo,Hhi], the difference
w=T_H-TloH satisfies

    Clo*w'=-H*w+(H-Hlo)*(Tout-TloH)<=-H*w, w(0)=0,

because the already-certified upper barrier TloH>=l>=Tout. The integrating
factor gives w<=0. Similarly T_H-ThiH>=0, so

    ThiH(t)<=T_H(t)<=TloH(t), for every t>=0.

There is no circular assumption that the actual intermediate trajectory is
comfortable; only the two independently certified barriers are used.
Now apply the positive-capacity filter for each fixed H to all C>=Clo.
Conversely both extreme plants belong to the box. We obtain the equivalence

    all C in[Clo,Chi],H in[Hlo,Hhi],all initial states/phases,t>=0 pass
    iff (Clo,Hlo) and (Clo,Hhi) pass those same quantifiers.

Equality is included. If Hlo=Hhi the two critical plants coincide. This is
an exact continuum reduction, not an unproved four-corner sampling rule.
When Tout may exceed l, the argument is unavailable; that hypothesis must
be checked before using the theorem. It holds for all 324 current cases.

## Continuous first horizon and periodic limit remain separate

For each critical plant, the unchanged forcing repeats after F=48 hours.
With contraction alpha=exp(-H*F/C), the accepted scalar repetition identity is

    T(nF+s)=(1-alpha^n)*Tper(s)+alpha^n*Tfirst(s), 0<=s<=F.

Thus all-future closed comfort is equivalent to both universal first-horizon
comfort and universal periodic-limit comfort. The first trajectory starts
at the actual initial band independently of weather phase; its weather
response starts from zero, not from a steady sinusoid.

During each unchanged heat hold the base temperature is monotone. The primary
uses positive-series exponential enclosures and the response radius

    R(t)=A*G*sqrt((1-e)^2+2e(1-cos(2*pi*t/P))),
    e=exp(-t/tau), G=1/sqrt(1+(2*pi*tau/P)^2).

Independent initial uncertainty adds rho*e. Exact dyadic interval covers
bound the whole time cell and all phases, with fixed depth/leaf caps.
Point violations retain strict enclosing phase-envelope intervals. One fixed
phase aligns the response vector at that point; the initial-band extreme
can be chosen independently. No phase reset or changing initial band is used.

The periodic heat-only base has extrema among every literal hold endpoint;
the weather radius is A*G. A strict periodic violation aligns one fixed phase
at a selected endpoint. With initial offset zero, a bound M on the initial
difference from that periodic state contracts as alpha^n*M. A doubling search
finds a finite cycle with certified error below the strict periodic margin,
producing a finite witness, not an earliest or physical violation time.

The original scalar exponential primitives cover arguments up to 2. The
critical plants need at most 4; argument halving followed by outward squaring
extends those enclosures without changing the old implementation. Source
hold times/duty are reused verbatim even though the actual H differs.

## Arithmetic, reuse and proof limits

All 5,832 roles remain. The 218 old certificates, 88 periodic-mean refutations
and 5,436 nominal-member refutations keep their source proofs. Only the 90
old unresolved roles request new critical-plant checks: 180 corner references
deduplicate to 114 point jobs. No role or failed job is silently dropped.
Remaining numerical caps or boundary ambiguities stay unresolved.

The secondary rebuilds plans from nominal C/H and the old relative widths.
It uses accepted alternating-series exponentials, a separate pi enclosure
and half-angle sine squares, rather than the primary positive-series/cosine
arithmetic. It propagates a zero-initial heat map and then the periodic fixed
state directly, rather than correcting nominal nodes by a center offset.
Every carried dyadic cover cell and periodic endpoint is independently checked.
It does not rerun adaptive discovery or the older source continuous covers.
Pure scalar and heat-path caches, Fraction, source data/I/O, older arithmetic
primitives and this written proof are shared. There is no formal proof
assistant or independent human mathematical review.

A worked control has constant input q=1, T0=0, tau1=1,tau2=2. Then
T1=1-exp(-t), T2=1-exp(-t/2), S=1-2exp(-t/2)+exp(-t), and
T2=(T1+S)/2. Each stays in [0,1]. With held heating then cooling, the
pointwise order of T1,T2 can reverse, while range preservation still holds.
The authored tests exercise this distinction and cases where only the first
horizon or only the periodic limit violates comfort.

Constant C/H and actual initial temperatures are assumptions. Changing C also
changes stored energy at a fixed temperature; no electrical saving is claimed
from that comparison. Physical capacity/conductance calibration, weather
metrology, time-varying capacity terms, humidity/defrost, equipment qualification,
native/consumer admission and operating authority remain open. Every frozen
source outcome and recovered-laptop reconciliation boundary is preserved.
